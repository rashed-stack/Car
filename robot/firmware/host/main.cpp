// risha_mcu_host: the spine core running on Linux against the simulated hardware, serving the
// protocol byte stream on TCP 127.0.0.1 (PROTOCOL.md section 18).
//
//   risha_mcu_host [--port N] [--body glide|wade|none|unknown] [--dev-jumper]
//                  [--speed K] [--seconds S] [--quiet]
//
// --speed K runs K control ticks per 5 ms of wall-clock time (default 1 = real time, as section 18
// requires; K > 1 is for accelerated experiments). --seconds S exits after S seconds of simulated
// time (default: run until killed).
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

  int cs = -1;
  uint64_t t0 = mono_us(), next = t0;
  uint64_t ticks = 0, worst_us = 0;
  const uint64_t max_ticks = seconds > 0 ? (uint64_t)(seconds * 1000.0 / kTickMs) : 0;
  uint8_t buf[4096];
  while (!g_stop && (!max_ticks || ticks < max_ticks)) {
    // wait until the next tick, serving the sockets meanwhile
    for (;;) {
      uint64_t now = mono_us();
      int wait_ms = now >= next ? 0 : (int)((next - now) / 1000u);
      pollfd fds[2];
      int nf = 0;
      fds[nf++] = {ls, POLLIN, 0};
      if (cs >= 0) fds[nf++] = {cs, POLLIN, 0};
      int r = poll(fds, (nfds_t)nf, wait_ms);
      // the client socket first, so that a reconnect right after a close is not refused as a second client
      if (r > 0 && nf > 1 && (fds[1].revents & (POLLIN | POLLHUP | POLLERR))) {
        ssize_t n = recv(cs, buf, sizeof(buf), 0);
        if (n > 0) {
          g_ctrl.rx(buf, (size_t)n);
        } else {
          close(cs);
          cs = -1;
          g_ctrl.transport_closed();
          if (!quiet) fprintf(stderr, "client disconnected\n");
        }
      }
      if (r > 0 && (fds[0].revents & POLLIN)) {
        int c = accept(ls, nullptr, nullptr);
        if (c >= 0) {
          if (cs >= 0) {
            close(c);  // one client at a time
          } else {
            cs = c;
            setsockopt(cs, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
            if (!quiet) fprintf(stderr, "client connected\n");
          }
        }
      }
      if (mono_us() >= next) break;
    }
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
      if (cs >= 0 && send(cs, f, n, MSG_NOSIGNAL) != (ssize_t)n) {
        close(cs);
        cs = -1;
        g_ctrl.transport_closed();
      }
    }
  }
  if (!quiet) fprintf(stderr, "risha_mcu_host: %llu ticks, worst tick %llu us\n", (unsigned long long)ticks, (unsigned long long)worst_us);
  if (cs >= 0) close(cs);
  close(ls);
  return 0;
}
