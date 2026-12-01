// Cross-check of PROTOCOL.md sections 3.2 and 3.3 in C++17 with no heap.
// Reads lines "wire_hex raw_hex" (frame vectors) on stdin. For each line it
//   1. decodes the wire bytes with the COBS rule as written in section 3.3,
//   2. compares the result with raw_hex,
//   3. checks the CRC-16 with the function printed in section 3.2,
//   4. re-encodes the raw frame and compares it with wire_hex.
// Prints "ok N" and exits 0, or prints the first mismatch and exits 1.
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>

static uint16_t crc16(const uint8_t *p, size_t n) {
    uint16_t crc = 0xFFFF;
    while (n--) {
        crc ^= (uint16_t)(*p++) << 8;
        for (int i = 0; i < 8; i++)
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}

constexpr size_t kMaxRaw = 124, kMaxStuffed = 125;

// returns raw length, or -1 on a stuffing error
static int cobs_decode(const uint8_t *in, size_t n, uint8_t *out) {
    size_t i = 0, o = 0;
    while (i < n) {
        uint8_t code = in[i];
        if (code == 0 || i + code > n) return -1;
        for (uint8_t k = 1; k < code; k++) out[o++] = in[i + k];
        i += code;
        if (i < n) out[o++] = 0;
    }
    return (int)o;
}

static size_t cobs_encode(const uint8_t *in, size_t n, uint8_t *out) {
    size_t code_at = 0, o = 1;
    uint8_t code = 1;
    for (size_t i = 0; i < n; i++) {
        if (in[i] == 0) { out[code_at] = code; code_at = o++; code = 1; }
        else { out[o++] = in[i]; code++; }
    }
    out[code_at] = code;
    return o;
}

static int hex(const char *s, uint8_t *out, size_t cap) {
    size_t n = std::strlen(s);
    if (n % 2 || n / 2 > cap) return -1;
    for (size_t i = 0; i < n / 2; i++) {
        unsigned v;
        if (std::sscanf(s + 2 * i, "%2x", &v) != 1) return -1;
        out[i] = (uint8_t)v;
    }
    return (int)(n / 2);
}

int main() {
    char a[600], b[600];
    int count = 0;
    while (std::scanf("%599s %599s", a, b) == 2) {
        std::array<uint8_t, kMaxStuffed + 1> wire{};
        std::array<uint8_t, kMaxRaw> raw{}, dec{};
        std::array<uint8_t, kMaxStuffed + 1> enc{};
        int wn = hex(a, wire.data(), wire.size()), rn = hex(b, raw.data(), raw.size());
        if (wn < 2 || rn < 4 || wire[wn - 1] != 0) { std::printf("bad line %d\n", count); return 1; }
        int dn = cobs_decode(wire.data(), (size_t)wn - 1, dec.data());
        if (dn != rn || std::memcmp(dec.data(), raw.data(), (size_t)rn) != 0) { std::printf("decode mismatch at %d\n", count); return 1; }
        uint16_t crc = crc16(raw.data(), (size_t)rn - 2);
        if (raw[rn - 2] != (crc & 0xFF) || raw[rn - 1] != (crc >> 8)) { std::printf("crc mismatch at %d\n", count); return 1; }
        size_t en = cobs_encode(raw.data(), (size_t)rn, enc.data());
        enc[en++] = 0;
        if ((int)en != wn || std::memcmp(enc.data(), wire.data(), en) != 0) { std::printf("encode mismatch at %d\n", count); return 1; }
        count++;
    }
    const uint8_t check[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
    if (crc16(check, 9) != 0x29B1) { std::printf("check value wrong\n"); return 1; }
    std::printf("ok %d\n", count);
    return 0;
}
