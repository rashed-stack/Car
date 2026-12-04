// risha_mcu_host: the spine core running on Linux against the simulated hardware, serving the
// protocol byte stream on TCP 127.0.0.1 (PROTOCOL.md section 18).
//
//   risha_mcu_host [--port N] [--body glide|wade|none|unknown] [--dev-jumper]
//                  [--speed K] [--seconds S] [--quiet]
//
// --speed K runs K control ticks per 5 ms of wall-clock time (default 1 = real time, as section 18
// requires; K > 1 is for accelerated experiments). --seconds S exits after S seconds of simulated
// time (default: run until killed).
//
// Arrival times (review I-14, 2026-12-04). A spine on its own chip notes each byte when it arrives. This
// process can be put aside by the computer's scheduler for tens of milliseconds; it then runs the missed
// ticks back to back to keep its clock on the wall clock. It used to read everything that arrived meanwhile
// before the first of those ticks, so a HEARTBEAT that came on time was taken at the tick before the pause
// and the spine saw a heartbeat age of the pause plus one period: a 96 ms pause on a loaded computer gave a
// false LINK_LOST while the brain's largest heartbeat gap was 50 ms. Now a reader thread (real-time class
// when allowed) takes the bytes as they arrive and notes the time, and each tick gets the bytes that arrived
// up to its own time on the wall clock, as on the chip.
#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#include <condition_variable>
#include <deque>
#include <mutex>
#include <thread>
#include <vector>
#include <pthread.h>
#include <sched.h>

#include "risha/controller.h"
#include "sim_hal.h"

using namespace risha;

static volatile sig_atomic_t g_stop = 0;
static void on_signal(int) { g_stop = 1; }

static uint64_t mono_us() {
  timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (uint64_t)ts.tv_sec * 1000000u + (uint64_t)ts.tv_nsec / 1000u;
}

static Controller g_ctrl;  // static storage, as on the chip

int main(int argc, char** argv) {
  int port = (int)msg::kDefaultTcpPort;
  const char* body = "glide";
  bool jumper = false, quiet = false;
  int speed = 1;
  double seconds = 0;
  for (int i = 1; i < argc; ++i) {
    if (!strcmp(argv[i], "--port") && i + 1 < argc) port = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--body") && i + 1 < argc) body = argv[++i];
    else if (!strcmp(argv[i], "--dev-jumper")) jumper = true;
    else if (!strcmp(argv[i], "--speed") && i + 1 < argc) speed = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--seconds") && i + 1 < argc) seconds = atof(argv[++i]);
    else if (!strcmp(argv[i], "--quiet")) quiet = true;
    else {
      fprintf(stderr, "usage: %s [--port N] [--body glide|wade|none|unknown] [--dev-jumper] [--speed K] [--seconds S] [--quiet]\n", argv[0]);
      return 2;
    }
  }
  if (strcmp(body, "glide") && strcmp(body, "wade") && strcmp(body, "none") && strcmp(body, "unknown")) {
    fprintf(stderr, "unknown --body %s\n", body);
    return 2;
  }
  if (speed < 1) speed = 1;
  signal(SIGINT, on_signal);
  signal(SIGTERM, on_signal);
  signal(SIGPIPE, SIG_IGN);

  static SimHal hal(body, jumper);
  BuildConfig cfg;
  cfg.dev_build = true;
  cfg.host_build = true;
  cfg.reset_reason = msg::reset_reason::HOST_BUILD;
  cfg.boot_settle_ms = (uint32_t)lim::k_host_boot_ms;  // section 18 item 3 and I-8: exactly 300 ms in BOOT
  g_ctrl.begin(&hal, cfg, &hal);

  int ls = socket(AF_INET, SOCK_STREAM, 0);
  int one = 1;
  setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
  sockaddr_in addr{};
  addr.sin_family = AF_INET;
  addr.sin_port = htons((uint16_t)port);
  addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  if (bind(ls, (sockaddr*)&addr, sizeof(addr)) != 0 || listen(ls, 1) != 0) {
    fprintf(stderr, "cannot listen on 127.0.0.1:%d: %s\n", port, strerror(errno));
    return 1;
  }
  if (!quiet) fprintf(stderr, "risha_mcu_host: body %s, listening on 127.0.0.1:%d, speed x%d\n", body, port, speed);

  // ---- the reader thread: bytes from the client with their arrival time (see the header)
  struct Chunk {
    uint64_t t_us;
    bool closed;          // the client closed the connection (or it failed) after the bytes before this
    std::vector<uint8_t> bytes;
  };
  std::mutex mu;
  std::condition_variable cv;
  std::deque<Chunk> inbox;
  int reader_fd = -1;      // the socket the reader reads; set by the main thread, cleared by the reader at EOF
  bool quit = false;
  std::thread reader([&] {
    sched_param sp{};
    sp.sched_priority = 10;
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);  // best effort; an ordinary thread otherwise
    uint8_t rbuf[4096];
    for (;;) {
      int fd;
      {
        std::unique_lock<std::mutex> lk(mu);
        cv.wait(lk, [&] { return quit || reader_fd >= 0; });
        if (quit) return;
        fd = reader_fd;
      }
      pollfd p{fd, POLLIN, 0};
      int r = poll(&p, 1, 50);                // wakes now and then to see quit
      if (r <= 0) continue;
      ssize_t n = recv(fd, rbuf, sizeof(rbuf), 0);
      uint64_t t = mono_us();
      std::lock_guard<std::mutex> lk(mu);
      if (n > 0) {
        inbox.push_back(Chunk{t, false, std::vector<uint8_t>(rbuf, rbuf + n)});
      } else if (n == 0 || (errno != EINTR && errno != EAGAIN)) {
        inbox.push_back(Chunk{t, true, {}});
        reader_fd = -1;                       // the main thread closes the socket when it takes the marker
      }
    }
  });

  int cs = -1;             // the client socket (main thread); -1: none
  bool cs_dead = false;    // a send failed: no more sends; closed when the reader's marker comes
  int pending = -1;        // a new connection that came while the old one's close was not yet seen
  uint64_t pending_since = 0;
  // hand the controller every byte that arrived up to `until_us` (wall clock), in order
  auto deliver = [&](uint64_t until_us) {
    for (;;) {
      Chunk c;
      {
        std::lock_guard<std::mutex> lk(mu);
        if (inbox.empty() || inbox.front().t_us > until_us) return;
        c = std::move(inbox.front());
        inbox.pop_front();
      }
      if (!c.closed) {
        g_ctrl.rx(c.bytes.data(), c.bytes.size());
      } else if (cs >= 0) {
        close(cs);
        cs = -1;
        cs_dead = false;
        g_ctrl.transport_closed();
        if (!quiet) fprintf(stderr, "client disconnected\n");
      }
    }
  };
  auto adopt = [&](int c) {
    cs = c;
    cs_dead = false;
    setsockopt(cs, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
    {
      std::lock_guard<std::mutex> lk(mu);
      reader_fd = cs;
    }
    cv.notify_all();
    if (!quiet) fprintf(stderr, "client connected\n");
  };

  uint64_t t0 = mono_us(), next = t0;
  uint64_t ticks = 0, worst_us = 0;
  const uint64_t max_ticks = seconds > 0 ? (uint64_t)(seconds * 1000.0 / kTickMs) : 0;
  bool behind = false;
  while (!g_stop && (!max_ticks || ticks < max_ticks)) {
    // wait until the next tick, serving the listening socket meanwhile
    for (;;) {
      uint64_t now = mono_us();
      int wait_ms = now >= next ? 0 : (int)((next - now) / 1000u);
      if (wait_ms > 2) wait_ms = 2;           // also look at the inbox now and then (a close, then a reconnect)
      pollfd lfd{ls, POLLIN, 0};
      int r = poll(&lfd, 1, wait_ms);
      // the old connection's close first, so that a reconnect right after a close is not refused as a second
      // client; only bytes that arrived before this tick's time
      deliver(now < next ? now : next);
      if (r > 0 && (lfd.revents & POLLIN)) {
        int c = accept(ls, nullptr, nullptr);
        if (c >= 0) {
          if (cs < 0) {
            adopt(c);
          } else if (pending < 0) {
            pending = c;                      // the reader may not have seen the old one's close yet
            pending_since = mono_us();
          } else {
            close(c);                         // one client at a time
          }
        }
      }
      if (pending >= 0 && cs < 0) {
        int c = pending;
        pending = -1;
        adopt(c);
      } else if (pending >= 0 && mono_us() - pending_since > 100000u) {
        close(pending);                       // the first client is still there: one client at a time
        pending = -1;
      }
      if (mono_us() >= next) break;
    }
    {
      // diagnosis (review I-14 hunt): this process fell behind the wall clock, so the next ticks run back to
      // back to catch up; each still gets only the bytes that arrived up to its own time
      uint64_t lag = mono_us() - next;
      if (lag > 20000u && !behind && !quiet)
        fprintf(stderr, "late: tick %llu ran %llu us after its time\n", (unsigned long long)ticks, (unsigned long long)lag);
      behind = lag > 20000u;
    }
    deliver(next);
    next += 5000u / (uint64_t)speed;
    hal.advance(kTickMs);
    uint64_t a = mono_us();
    g_ctrl.tick();
    uint64_t b = mono_us();
    if (b - a > worst_us) worst_us = b - a;
    ++ticks;
    uint8_t f[msg::kMaxWireFrame];
    size_t n;
    while ((n = g_ctrl.tx_pop(f, sizeof(f))) > 0) {
      if (cs >= 0 && !cs_dead && send(cs, f, n, MSG_NOSIGNAL) != (ssize_t)n) {
        cs_dead = true;                       // the reader sees the end and the close is handled in order
        shutdown(cs, SHUT_RDWR);
      }
    }
  }
  {
    std::lock_guard<std::mutex> lk(mu);
    quit = true;
  }
  cv.notify_all();
  if (cs >= 0) shutdown(cs, SHUT_RDWR);
  reader.join();
  if (!quiet) fprintf(stderr, "risha_mcu_host: %llu ticks, worst tick %llu us\n", (unsigned long long)ticks, (unsigned long long)worst_us);
  if (cs >= 0) close(cs);
  if (pending >= 0) close(pending);
  close(ls);
  return 0;
}
