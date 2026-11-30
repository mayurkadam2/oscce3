# system_monitor.py - simple Linux system resource monitor using /proc
import os, time

TICKS = os.sysconf("SC_CLK_TCK")
STATES = {"R": "Running", "S": "Sleeping", "D": "Disk-Wait", "Z": "Zombie", "T": "Stopped", "I": "Idle"}


def cpu_times():
    """Total and idle CPU time of the whole system from /proc/stat."""
    values = [int(x) for x in open("/proc/stat").readline().split()[1:]]
    return sum(values), values[3] + values[4]          # total, idle+iowait


def memory():
    """Total and used memory (MB) from /proc/meminfo."""
    info = {}
    for line in open("/proc/meminfo"):
        key, value = line.split(":")
        info[key] = int(value.split()[0]) // 1024
    return info["MemTotal"], info["MemTotal"] - info["MemAvailable"]


def processes():
    """Return {pid: (name, state, cpu_ticks, memory_MB)} for all processes."""
    result = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            stat = open(f"/proc/{pid}/stat").read()
            name = stat[stat.find("(") + 1:stat.rfind(")")]
            f = stat[stat.rfind(")") + 2:].split()
            mem = int(f[21]) * os.sysconf("SC_PAGE_SIZE") / 1024 / 1024   # rss pages -> MB
            result[int(pid)] = (name, STATES.get(f[0], f[0]), int(f[11]) + int(f[12]), mem)
        except (FileNotFoundError, ProcessLookupError):
            pass                                        # process ended while reading
    return result


while True:
    total1, idle1 = cpu_times()
    procs1 = processes()
    time.sleep(1)
    total2, idle2 = cpu_times()
    procs2 = processes()

    cpu = 100 * (1 - (idle2 - idle1) / (total2 - total1))
    mem_total, mem_used = memory()

    os.system("clear")
    print(f"CPU usage : {cpu:.1f} %")
    print(f"Memory    : {mem_used} MB / {mem_total} MB ({100 * mem_used / mem_total:.1f} %)")
    print(f"Load avg  : {open('/proc/loadavg').read().split()[0]}")
    print(f"Processes : {len(procs2)}\n")

    print(f"{'PID':>7} {'NAME':<16} {'STATE':<10} {'CPU %':>6} {'MEM MB':>8}")
    rows = []
    for pid, (name, state, ticks, mem) in procs2.items():
        old = procs1.get(pid, (0, 0, ticks, 0))[2]
        rows.append((100 * (ticks - old) / TICKS, pid, name, state, mem))
    for cpu_p, pid, name, state, mem in sorted(rows, reverse=True)[:10]:
        print(f"{pid:>7} {name[:16]:<16} {state:<10} {cpu_p:>6.1f} {mem:>8.1f}")
    print("\nPress Ctrl+C to stop")
