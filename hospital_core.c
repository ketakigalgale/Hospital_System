/*
 * ============================================================
 *  HOSPITAL BED ALLOCATION SYSTEM - C BACKEND
 *  Data Structures Used:
 *    1. Min-Heap (Priority Queue) - Patient Waiting Queue
 *    2. Singly Linked List       - Bed Management
 * ============================================================
 *  Usage (called by Python via subprocess):
 *    hospital_core.exe <command> [args...]
 *
 *  Commands:
 *    add_patient   <id> <name> <priority> <ward>
 *    allocate_bed  <bed_id> <patient_id>
 *    discharge     <bed_id>
 *    add_bed       <bed_id> <ward>
 *    status
 *    queue_status
 * ============================================================
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* ── Constants ─────────────────────────────────────── */
#define MAX_PATIENTS  200
#define MAX_NAME      64
#define MAX_WARD      32
#define DATA_FILE     "hospital_data.txt"

/* Priority levels (lower number = higher priority) */
#define PRIORITY_EMERGENCY  1
#define PRIORITY_ICU        2
#define PRIORITY_GENERAL    3

/* ── Patient structure ──────────────────────────────── */
typedef struct {
    int    id;
    char   name[MAX_NAME];
    int    priority;        /* 1=Emergency, 2=ICU, 3=General */
    char   ward[MAX_WARD];
    long   arrival_time;    /* Unix timestamp */
    int    wait_minutes;    /* computed waiting time */
} Patient;

/* ── Min-Heap (Priority Queue) ──────────────────────── */
typedef struct {
    Patient data[MAX_PATIENTS];
    int     size;
} MinHeap;

/* ── Bed Node (Linked List) ─────────────────────────── */
typedef struct BedNode {
    int           bed_id;
    char          ward[MAX_WARD];
    int           occupied;          /* 0=free, 1=occupied */
    int           patient_id;        /* -1 if free */
    char          patient_name[MAX_NAME];
    long          admission_time;
    struct BedNode *next;
} BedNode;

/* ── Globals ────────────────────────────────────────── */
MinHeap   waitQueue;
BedNode  *bedHead = NULL;

/* ============================================================
 *  MIN-HEAP OPERATIONS
 * ============================================================ */

/* Compare patients: first by priority, then by arrival time */
int compare_patients(Patient *a, Patient *b) {
    if (a->priority != b->priority)
        return a->priority - b->priority;
    return (int)(a->arrival_time - b->arrival_time);
}

void heap_swap(int i, int j) {
    Patient tmp = waitQueue.data[i];
    waitQueue.data[i] = waitQueue.data[j];
    waitQueue.data[j] = tmp;
}

void heapify_up(int idx) {
    while (idx > 0) {
        int parent = (idx - 1) / 2;
        if (compare_patients(&waitQueue.data[idx],
                             &waitQueue.data[parent]) < 0) {
            heap_swap(idx, parent);
            idx = parent;
        } else break;
    }
}

void heapify_down(int idx) {
    int n = waitQueue.size;
    while (1) {
        int left  = 2*idx + 1;
        int right = 2*idx + 2;
        int smallest = idx;
        if (left  < n && compare_patients(&waitQueue.data[left],
                                          &waitQueue.data[smallest]) < 0)
            smallest = left;
        if (right < n && compare_patients(&waitQueue.data[right],
                                          &waitQueue.data[smallest]) < 0)
            smallest = right;
        if (smallest == idx) break;
        heap_swap(idx, smallest);
        idx = smallest;
    }
}

/* Insert patient into heap */
int heap_insert(Patient p) {
    if (waitQueue.size >= MAX_PATIENTS) return 0;
    waitQueue.data[waitQueue.size++] = p;
    heapify_up(waitQueue.size - 1);
    return 1;
}

/* Remove and return highest-priority patient */
Patient heap_pop(void) {
    Patient top = waitQueue.data[0];
    waitQueue.data[0] = waitQueue.data[--waitQueue.size];
    heapify_down(0);
    return top;
}

/* Check if patient id exists in heap */
int heap_contains(int patient_id) {
    for (int i = 0; i < waitQueue.size; i++)
        if (waitQueue.data[i].id == patient_id) return 1;
    return 0;
}

/* Remove a specific patient from heap by id */
int heap_remove_by_id(int patient_id) {
    for (int i = 0; i < waitQueue.size; i++) {
        if (waitQueue.data[i].id == patient_id) {
            waitQueue.data[i] = waitQueue.data[--waitQueue.size];
            heapify_down(i);
            heapify_up(i);
            return 1;
        }
    }
    return 0;
}

/* ============================================================
 *  LINKED LIST (BED) OPERATIONS
 * ============================================================ */

/* Add a new bed to the linked list */
int bed_add(int bed_id, const char *ward) {
    /* Check duplicate */
    BedNode *cur = bedHead;
    while (cur) {
        if (cur->bed_id == bed_id) return 0;
        cur = cur->next;
    }
    BedNode *node = (BedNode*)malloc(sizeof(BedNode));
    if (!node) return 0;
    node->bed_id       = bed_id;
    strncpy(node->ward, ward, MAX_WARD-1);
    node->ward[MAX_WARD-1] = '\0';
    node->occupied     = 0;
    node->patient_id   = -1;
    node->patient_name[0] = '\0';
    node->admission_time  = 0;
    node->next         = bedHead;
    bedHead            = node;
    return 1;
}

/* Find bed by id */
BedNode* bed_find(int bed_id) {
    BedNode *cur = bedHead;
    while (cur) {
        if (cur->bed_id == bed_id) return cur;
        cur = cur->next;
    }
    return NULL;
}

/* Find first free bed in a given ward */
BedNode* bed_find_free(const char *ward) {
    BedNode *cur = bedHead;
    while (cur) {
        if (!cur->occupied && strcmp(cur->ward, ward) == 0)
            return cur;
        cur = cur->next;
    }
    return NULL;
}

/* Allocate a specific bed to a patient */
int bed_allocate(int bed_id, int patient_id,
                 const char *patient_name) {
    BedNode *bed = bed_find(bed_id);
    if (!bed || bed->occupied) return 0;
    bed->occupied      = 1;
    bed->patient_id    = patient_id;
    strncpy(bed->patient_name, patient_name, MAX_NAME-1);
    bed->patient_name[MAX_NAME-1] = '\0';
    bed->admission_time = (long)time(NULL);
    return 1;
}

/* Discharge a patient from a bed */
int bed_discharge(int bed_id) {
    BedNode *bed = bed_find(bed_id);
    if (!bed || !bed->occupied) return 0;
    bed->occupied     = 0;
    bed->patient_id   = -1;
    bed->patient_name[0] = '\0';
    bed->admission_time  = 0;
    return 1;
}

/* ============================================================
 *  PERSISTENCE  (simple flat-file)
 * ============================================================ */

void save_data(void) {
    FILE *f = fopen(DATA_FILE, "w");
    if (!f) return;

    /* Save beds */
    BedNode *cur = bedHead;
    int bed_count = 0;
    BedNode *tmp = bedHead;
    while (tmp) { bed_count++; tmp = tmp->next; }

    fprintf(f, "BEDS %d\n", bed_count);
    cur = bedHead;
    while (cur) {
        fprintf(f, "%d|%s|%d|%d|%s|%ld\n",
                cur->bed_id, cur->ward, cur->occupied,
                cur->patient_id, cur->patient_name,
                cur->admission_time);
        cur = cur->next;
    }

    /* Save queue */
    fprintf(f, "QUEUE %d\n", waitQueue.size);
    for (int i = 0; i < waitQueue.size; i++) {
        Patient *p = &waitQueue.data[i];
        fprintf(f, "%d|%s|%d|%s|%ld\n",
                p->id, p->name, p->priority,
                p->ward, p->arrival_time);
    }
    fclose(f);
}

void load_data(void) {
    FILE *f = fopen(DATA_FILE, "r");
    if (!f) return;

    char line[256];
    int bed_count = 0, queue_count = 0;

    if (fgets(line, sizeof(line), f)) {
        sscanf(line, "BEDS %d", &bed_count);
        for (int i = 0; i < bed_count; i++) {
            if (!fgets(line, sizeof(line), f)) break;
            /* Remove trailing newline */
            line[strcspn(line, "\n")] = '\0';

            BedNode *node = (BedNode*)malloc(sizeof(BedNode));
            if (!node) continue;
            char pname[MAX_NAME] = "";
            sscanf(line, "%d|%31[^|]|%d|%d|%63[^|]|%ld",
                   &node->bed_id, node->ward,
                   &node->occupied, &node->patient_id,
                   node->patient_name, &node->admission_time);
            node->next = bedHead;
            bedHead    = node;
        }
    }

    if (fgets(line, sizeof(line), f)) {
        sscanf(line, "QUEUE %d", &queue_count);
        for (int i = 0; i < queue_count; i++) {
            if (!fgets(line, sizeof(line), f)) break;
            line[strcspn(line, "\n")] = '\0';
            Patient p;
            sscanf(line, "%d|%63[^|]|%d|%31[^|]|%ld",
                   &p.id, p.name, &p.priority,
                   p.ward, &p.arrival_time);
            p.wait_minutes = (int)((time(NULL) - p.arrival_time) / 60);
            heap_insert(p);
        }
    }
    fclose(f);
}

/* ============================================================
 *  COMMAND HANDLERS  (output is JSON-like lines for Python)
 * ============================================================ */

const char* priority_name(int p) {
    if (p == 1) return "Emergency";
    if (p == 2) return "ICU";
    return "General";
}

/* CMD: add_patient <id> <name_with_underscores> <priority> <ward> */
void cmd_add_patient(int argc, char **argv) {
    if (argc < 6) { printf("ERROR|Missing args\n"); return; }
    int id       = atoi(argv[2]);
    char *name   = argv[3];   /* underscores replaced by spaces later in Python */
    int priority = atoi(argv[4]);
    char *ward   = argv[5];

    /* Replace underscores in name with spaces */
    for (int i = 0; name[i]; i++)
        if (name[i] == '_') name[i] = ' ';

    if (heap_contains(id)) {
        printf("ERROR|Patient ID %d already in queue\n", id);
        return;
    }
    if (priority < 1 || priority > 3) {
        printf("ERROR|Priority must be 1 2 or 3\n"); return;
    }

    Patient p;
    p.id           = id;
    p.priority     = priority;
    p.arrival_time = (long)time(NULL);
    p.wait_minutes = 0;
    strncpy(p.name, name, MAX_NAME-1); p.name[MAX_NAME-1] = '\0';
    strncpy(p.ward, ward, MAX_WARD-1); p.ward[MAX_WARD-1] = '\0';

    if (heap_insert(p)) {
        save_data();
        printf("OK|Patient %d (%s) added to %s queue with priority %s\n",
               id, name, ward, priority_name(priority));
    } else {
        printf("ERROR|Queue full\n");
    }
}

/* CMD: allocate_bed <bed_id> <patient_id> */
void cmd_allocate_bed(int argc, char **argv) {
    if (argc < 4) { printf("ERROR|Missing args\n"); return; }
    int bed_id     = atoi(argv[2]);
    int patient_id = atoi(argv[3]);

    /* Find patient in heap */
    Patient pat;
    int found = 0;
    for (int i = 0; i < waitQueue.size; i++) {
        if (waitQueue.data[i].id == patient_id) {
            pat = waitQueue.data[i];
            found = 1; break;
        }
    }
    if (!found) { printf("ERROR|Patient %d not in waiting queue\n", patient_id); return; }

    BedNode *bed = bed_find(bed_id);
    if (!bed)          { printf("ERROR|Bed %d not found\n", bed_id); return; }
    if (bed->occupied) { printf("ERROR|Bed %d already occupied\n", bed_id); return; }

    /* Ward match check */
    if (strcmp(bed->ward, pat.ward) != 0) {
        printf("ERROR|Ward mismatch: bed is %s, patient needs %s\n",
               bed->ward, pat.ward);
        return;
    }

    heap_remove_by_id(patient_id);
    bed_allocate(bed_id, patient_id, pat.name);
    save_data();
    printf("OK|Bed %d allocated to patient %d (%s) in %s ward\n",
           bed_id, patient_id, pat.name, bed->ward);
}

/* CMD: auto_allocate  — assign top-priority patient to best free bed */
void cmd_auto_allocate(int argc, char **argv) {
    (void)argc; (void)argv;
    if (waitQueue.size == 0) {
        printf("ERROR|No patients in waiting queue\n"); return;
    }
    Patient top = waitQueue.data[0];  /* peek top */
    BedNode *bed = bed_find_free(top.ward);
    if (!bed) {
        printf("ERROR|No free bed in %s ward for patient %d (%s)\n",
               top.ward, top.id, top.name);
        return;
    }
    heap_pop();
    bed_allocate(bed->bed_id, top.id, top.name);
    save_data();
    printf("OK|AUTO: Bed %d allocated to patient %d (%s) [Priority:%s Ward:%s]\n",
           bed->bed_id, top.id, top.name,
           priority_name(top.priority), top.ward);
}

/* CMD: discharge <bed_id> */
void cmd_discharge(int argc, char **argv) {
    if (argc < 3) { printf("ERROR|Missing args\n"); return; }
    int bed_id = atoi(argv[2]);
    BedNode *bed = bed_find(bed_id);
    if (!bed)          { printf("ERROR|Bed %d not found\n", bed_id); return; }
    if (!bed->occupied){ printf("ERROR|Bed %d is already free\n", bed_id); return; }
    int pid = bed->patient_id;
    char pname[MAX_NAME];
    strncpy(pname, bed->patient_name, MAX_NAME-1);
    bed_discharge(bed_id);
    save_data();
    printf("OK|Patient %d (%s) discharged from Bed %d\n", pid, pname, bed_id);
}

/* CMD: add_bed <bed_id> <ward> */
void cmd_add_bed(int argc, char **argv) {
    if (argc < 4) { printf("ERROR|Missing args\n"); return; }
    int  bed_id = atoi(argv[2]);
    char *ward  = argv[3];
    if (bed_add(bed_id, ward)) {
        save_data();
        printf("OK|Bed %d added to %s ward\n", bed_id, ward);
    } else {
        printf("ERROR|Bed %d already exists\n", bed_id);
    }
}

/* CMD: status  — print all beds as pipe-separated rows */
void cmd_status(void) {
    BedNode *cur = bedHead;
    int count = 0;
    printf("BEDS_START\n");
    while (cur) {
        long hrs = 0;
        if (cur->occupied && cur->admission_time > 0)
            hrs = (time(NULL) - cur->admission_time) / 3600;
        printf("BED|%d|%s|%s|%d|%s|%ld\n",
               cur->bed_id,
               cur->ward,
               cur->occupied ? "Occupied" : "Free",
               cur->patient_id,
               cur->patient_name[0] ? cur->patient_name : "None",
               hrs);
        count++;
        cur = cur->next;
    }
    printf("BEDS_END|%d\n", count);
}

/* CMD: queue_status  — print all waiting patients */
void cmd_queue_status(void) {
    printf("QUEUE_START\n");
    /* Print heap contents sorted: iterate all (heap gives best first peek) */
    /* Copy and sort for display */
    Patient temp[MAX_PATIENTS];
    int n = waitQueue.size;
    memcpy(temp, waitQueue.data, n * sizeof(Patient));

    /* Bubble sort by priority then arrival */
    for (int i = 0; i < n-1; i++)
        for (int j = 0; j < n-i-1; j++)
            if (compare_patients(&temp[j], &temp[j+1]) > 0) {
                Patient t = temp[j]; temp[j] = temp[j+1]; temp[j+1] = t;
            }

    long now = (long)time(NULL);
    for (int i = 0; i < n; i++) {
        int wait_min = (int)((now - temp[i].arrival_time) / 60);
        printf("PATIENT|%d|%s|%d|%s|%s|%d\n",
               temp[i].id, temp[i].name, temp[i].priority,
               priority_name(temp[i].priority),
               temp[i].ward, wait_min);
    }
    printf("QUEUE_END|%d\n", n);
}

/* CMD: stats */
void cmd_stats(void) {
    int total=0, occupied=0, free_beds=0;
    int emer=0, icu=0, gen=0;
    BedNode *cur = bedHead;
    while (cur) {
        total++;
        if (cur->occupied) {
            occupied++;
            if (strcmp(cur->ward,"Emergency")==0) emer++;
            else if (strcmp(cur->ward,"ICU")==0)  icu++;
            else gen++;
        }
        cur = cur->next;
    }
    free_beds = total - occupied;
    printf("STATS|%d|%d|%d|%d|%d|%d|%d\n",
           total, occupied, free_beds,
           emer, icu, gen, waitQueue.size);
}

/* CMD: reset  — clear all data */
void cmd_reset(void) {
    /* Free linked list */
    BedNode *cur = bedHead;
    while (cur) {
        BedNode *nx = cur->next;
        free(cur); cur = nx;
    }
    bedHead = NULL;
    waitQueue.size = 0;
    remove(DATA_FILE);
    printf("OK|All data cleared\n");
}

/* ============================================================
 *  MAIN
 * ============================================================ */
int main(int argc, char **argv) {
    /* Load persisted data first */
    waitQueue.size = 0;
    load_data();

    if (argc < 2) {
        printf("ERROR|No command given\n");
        return 1;
    }

    char *cmd = argv[1];

    if      (strcmp(cmd, "add_patient")   == 0) cmd_add_patient(argc, argv);
    else if (strcmp(cmd, "allocate_bed")  == 0) cmd_allocate_bed(argc, argv);
    else if (strcmp(cmd, "auto_allocate") == 0) cmd_auto_allocate(argc, argv);
    else if (strcmp(cmd, "discharge")     == 0) cmd_discharge(argc, argv);
    else if (strcmp(cmd, "add_bed")       == 0) cmd_add_bed(argc, argv);
    else if (strcmp(cmd, "status")        == 0) cmd_status();
    else if (strcmp(cmd, "queue_status")  == 0) cmd_queue_status();
    else if (strcmp(cmd, "stats")         == 0) cmd_stats();
    else if (strcmp(cmd, "reset")         == 0) cmd_reset();
    else printf("ERROR|Unknown command: %s\n", cmd);

    /* Free linked list memory */
    BedNode *cur = bedHead;
    while (cur) {
        BedNode *nx = cur->next;
        free(cur); cur = nx;
    }
    return 0;
}