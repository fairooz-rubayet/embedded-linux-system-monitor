/* cmonitor: minimal C telemetry probe for Linux.
 *
 * Prints one JSON object per snapshot to stdout: memory totals from
 * /proc/meminfo, uptime from /proc/uptime and load averages from
 * /proc/loadavg.  Usage: cmonitor [samples]  (default 1, 1s apart).
 * Exit status is non-zero with a message on stderr if /proc is
 * unreadable (i.e. not running on Linux).
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int read_pair(const char* path, const char* key, long* out) {
    FILE* f = fopen(path, "r");
    if (!f) return -1;
    char line[256];
    int found = -1;
    while (fgets(line, sizeof(line), f)) {
        if (strncmp(line, key, strlen(key)) == 0) {
            const char* p = line + strlen(key);
            while (*p == ' ' || *p == '\t') p++;
            *out = strtol(p, NULL, 10);
            found = 0;
            break;
        }
    }
    fclose(f);
    return found;
}

static int snapshot(void) {
    long total = -1, avail = -1;
    double uptime = -1.0, l1 = -1.0, l5 = -1.0, l15 = -1.0;
    if (read_pair("/proc/meminfo", "MemTotal:", &total) != 0 ||
        read_pair("/proc/meminfo", "MemAvailable:", &avail) != 0) {
        fprintf(stderr, "cmonitor: cannot read /proc/meminfo (Linux required)\n");
        return 1;
    }
    FILE* f = fopen("/proc/uptime", "r");
    if (f) { if (fscanf(f, "%lf", &uptime) != 1) uptime = -1.0; fclose(f); }
    f = fopen("/proc/loadavg", "r");
    if (f) {
        if (fscanf(f, "%lf %lf %lf", &l1, &l5, &l15) != 3) { l1 = l5 = l15 = -1.0; }
        fclose(f);
    }
    double used_pct = total > 0 ? 100.0 * (1.0 - (double)avail / (double)total) : 0.0;
    printf("{\"mem_total_kb\":%ld,\"mem_available_kb\":%ld,\"mem_used_percent\":%.1f,"
           "\"uptime_s\":%.1f,\"loadavg\":[%.2f,%.2f,%.2f]}\n",
           total, avail, used_pct, uptime, l1, l5, l15);
    fflush(stdout);
    return 0;
}

int main(int argc, char** argv) {
    int samples = 1;
    if (argc > 2) {
        fprintf(stderr, "usage: cmonitor [samples]\n");
        return 2;
    }
    if (argc == 2) {
        samples = atoi(argv[1]);
        if (samples < 1) {
            fprintf(stderr, "cmonitor: samples must be >= 1\n");
            return 2;
        }
    }
    for (int i = 0; i < samples; i++) {
        if (snapshot() != 0) return 1;
        if (i + 1 < samples) sleep(1);
    }
    return 0;
}
