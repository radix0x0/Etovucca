/*
 * Etovucca (BallotSec Quest CTF) - Stage 4: Tally Audit Binary
 *
 * NOTICE: This program is intentionally vulnerable (unbounded strcpy into a
 * fixed-size stack buffer) for educational Capture The Flag (CTF) training
 * inside an isolated Docker container. Do not deploy in production.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void print_audit_seal(void) {
    const char *flag = getenv("ETOVUCCA_FLAG_4");
    if (flag == NULL) {
        flag = "FLAG{etovucca_stage4_memory_corruption}";
    }
    printf("[tally_audit] Audit seal verified: %s\n", flag);
}

static void process_batch_label(const char *input) {
    char batch_buf[64];
    /* Intentionally vulnerable: unbounded copy for CTF Stage 4 training. */
    strcpy(batch_buf, input);
    printf("[tally_audit] Processing election batch: %s\n", batch_buf);
}

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <batch-label>\n", argv[0]);
        return 1;
    }

    if (strcmp(argv[1], "--seal") == 0) {
        print_audit_seal();
        return 0;
    }

    process_batch_label(argv[1]);
    return 0;
}
