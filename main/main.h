#ifndef MAIN_H_
#define MAIN_H_

void restart_with_reason(const char *reason);
void restart(void);

/*
 * Why the board came up, for /api/system/info. The first is what the silicon
 * reported (brownout, panic, watchdog, power glitch); the second is the string
 * restart_with_reason() stored before a deliberate restart, or "None" when the
 * firmware did not choose to go down. Both are valid from early in app_main
 * and never change afterwards.
 */
const char *system_last_reset_reason(void);
const char *system_last_restart_reason(void);

/* Both defined in main.c. Declared here because the memory census is called
 * from health_maintenance_task rather than from a task of its own -- see the
 * call site for why there is no longer a memory_monitor_task. */
void improved_memory_monitor(void);
void analyze_task_memory(void);

/*
 * Reports the internal pool when the floor moves, and at named points during
 * start-up. Both run on whatever task calls them -- a 3 KB stack for a monitor
 * task of its own is what stopped asic_result_0 being created once already.
 *
 * They are not allocation-free: the log hook malloc()s twice per line, from
 * the same pool these measure. See the comment on heap_mark() in main.c before
 * calling either from anywhere new, and keep heap_watermark_moved() to one
 * caller -- its floor is a function-local static.
 */
void heap_mark(const char *stage);
bool heap_watermark_moved(void);

/*
 * The smallest largest-free-DMA-block those two have sampled since boot, the
 * free DMA bytes read beside it, and the uptime in seconds when it was set.
 * Sampled, so an upper bound on the true minimum -- see main.c. Returns
 * false until the first sample.
 */
bool heap_dma_block_floor(size_t *largest, size_t *free_at, uint32_t *at_s);

/* Seconds since boot when the internal and DMA free-byte floors last fell, as
 * noticed by the health loop (up to ~2 s late), and how many times either has
 * fallen. False until the loop's first pass. */
bool heap_floor_times(uint32_t *internal_at_s, uint32_t *dma_at_s, uint32_t *moves);

/* One allocation that failed outright. free_bytes and largest are for the
 * requested caps, read in the hook, and only when heap_read is true (not read
 * from an ISR). func is IDF's __func__ for the allocator that failed. */
typedef struct {
    uint32_t size;
    uint32_t caps;
    const char *func;
    int64_t at_us;
    uint32_t free_bytes;
    uint32_t largest;
    bool heap_read;
} heap_alloc_fail_t;

/* Registers the failed-allocation hook. Call once, first thing in app_main. */
void heap_alloc_fail_install(void);

/* Failures since boot; copies the first and last into either pointer that is
 * not NULL. Both records are meaningless while the count is 0. */
uint32_t heap_alloc_failures(heap_alloc_fail_t *first, heap_alloc_fail_t *last);

#endif /* MAIN_H_ */
