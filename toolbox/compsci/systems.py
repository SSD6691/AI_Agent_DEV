"""
toolbox/compsci/systems.py

Computer systems: processors, memory, operating systems, embedded devices and distributed clocks (the study
roadmap's high-school and university stages). Each group name below is a roadmap group of the calculator's stage:

High school
    Systems:                   little_man_computer (assemble and run LMC programs: the fetch-decode-execute
                               cycle), cpu_performance (clock, CPI, MIPS, Amdahl's law)
University
    Architecture:              cache_simulator (direct-mapped and set-associative, LRU or FIFO),
                               pipeline_hazards (a 5-stage pipeline with and without forwarding)
    Operating systems:         cpu_scheduling (FCFS, SJF, SRTF, round robin, priority), page_replacement (FIFO,
                               LRU, OPT, clock; Belady's anomaly), bankers_algorithm, address_translation (pages,
                               frames, TLB effective access time), disk_scheduling (FCFS, SSTF, SCAN, C-SCAN, LOOK,
                               C-LOOK)
    Platforms:                 iot_battery_life (duty-cycled embedded devices)
    Distributed and parallel:  vector_clocks (Lamport and vector timestamps, happened-before and concurrency)

Every simulation is bounded (steps, sizes), so no input can make it run for long.
"""

import math
import re

from ..errors import ToolboxError
from ._base import cs_operation, int_list, integer, limited_text, number, number_list, pick, positive, text, tidy

# ---------------------------------------------------------------------------- Little Man Computer

LMC_OPCODES = {"ADD": 100, "SUB": 200, "STA": 300, "STO": 300, "LDA": 500, "BRA": 600, "BRZ": 700, "BRP": 800,
               "INP": 901, "OUT": 902, "OTC": 922, "HLT": 0, "COB": 0, "DAT": None}


@cs_operation("high", "Systems", 'little_man_computer("INP\\nSTA first\\nINP\\nADD first\\nOUT\\nHLT\\nfirst DAT", [12, 30])')
def little_man_computer(program, inputs=None, max_steps=10_000):
    """
    Assemble and run a Little Man Computer program - the classic model of the fetch-decode-execute cycle with 100
    memory mailboxes and one accumulator. Instructions: INP, OUT, OTC, LDA, STA, ADD, SUB, BRA, BRZ, BRP, HLT
    and DAT, with labels. Gives the machine code, the outputs and a trace of the program counter and accumulator.

    Inputs:
        program (str):         Assembly, one instruction per line: "[label] MNEMONIC [operand]"; // starts a comment.
        inputs (list[int]):    Values for INP to read, in order (0-999).
        max_steps (int):       Stop after this many instructions (1-100,000), so loops cannot run forever.

    Returns:
        dict: {"machine code", "outputs", "steps", "halted", "accumulator", "trace" (first 200 steps), "memory used"}.
    """
    source = limited_text(program, "program", 20_000)
    queue = list(int_list(inputs, "inputs", 0, 1000, 0, 999)) if inputs else []
    limit = integer(max_steps, "max_steps", 1, 100_000)
    lines = []
    for number_, raw in enumerate(source.splitlines(), 1):
        line = re.split(r"//|#|;", raw)[0].strip()
        if not line:
            continue
        words = line.split()
        if words[0].upper() in LMC_OPCODES:
            label, mnemonic, operand = None, words[0].upper(), words[1:]
        elif len(words) > 1 and words[1].upper() in LMC_OPCODES:
            label, mnemonic, operand = words[0], words[1].upper(), words[2:]
        else:
            raise ToolboxError(f"Line {number_}: unknown instruction in '{raw.strip()}'.")
        if len(operand) > 1:
            raise ToolboxError(f"Line {number_}: too many operands in '{raw.strip()}'.")
        lines.append((number_, label, mnemonic, operand[0] if operand else None))
    if len(lines) > 100:
        raise ToolboxError("An LMC program can use at most 100 mailboxes.")
    labels = {}
    for address, (number_, label, _, _) in enumerate(lines):
        if label:
            if label in labels:
                raise ToolboxError(f"Line {number_}: the label '{label}' is defined twice.")
            labels[label] = address
    memory = [0] * 100
    for address, (number_, _, mnemonic, operand) in enumerate(lines):
        if operand is not None:
            if operand in labels:
                value = labels[operand]
            elif re.fullmatch(r"-?\d+", operand):
                value = int(operand)
            else:
                raise ToolboxError(f"Line {number_}: '{operand}' is not a label or number.")
        else:
            value = 0
        if mnemonic == "DAT":
            if not -999 <= value <= 999:
                raise ToolboxError(f"Line {number_}: DAT values must be between -999 and 999.")
            memory[address] = value % 1000
        elif mnemonic in ("INP", "OUT", "OTC", "HLT", "COB"):
            memory[address] = LMC_OPCODES[mnemonic]
        else:
            if operand is None or not 0 <= value <= 99:
                raise ToolboxError(f"Line {number_}: {mnemonic} needs a mailbox 0-99.")
            memory[address] = LMC_OPCODES[mnemonic] + value
    code = list(memory[:len(lines)])
    accumulator, pc, negative, outputs, trace, steps, halted = 0, 0, False, [], [], 0, False
    while steps < limit:
        instruction = memory[pc]
        steps += 1
        op, address = divmod(instruction, 100)
        before = pc
        pc = (pc + 1) % 100
        if instruction == 0:
            halted = True
            name = "HLT"
        elif op == 1:
            total = accumulator + memory[address]
            accumulator, negative, name = total % 1000, False, f"ADD {address}"
        elif op == 2:
            total = accumulator - memory[address]
            negative, accumulator, name = total < 0, total % 1000, f"SUB {address}"
        elif op == 3:
            memory[address], name = accumulator, f"STA {address}"
        elif op == 5:
            accumulator, negative, name = memory[address], False, f"LDA {address}"
        elif op == 6:
            pc, name = address, f"BRA {address}"
        elif op == 7:
            name = f"BRZ {address}"
            if accumulator == 0 and not negative:
                pc = address
        elif op == 8:
            name = f"BRP {address}"
            if not negative:
                pc = address
        elif instruction == 901:
            if not queue:
                raise ToolboxError(f"Step {steps}: INP needs another input value (give more inputs).")
            accumulator, negative, name = queue.pop(0), False, "INP"
        elif instruction == 902:
            outputs.append(accumulator)
            name = "OUT"
        elif instruction == 922:
            outputs.append(chr(accumulator) if 32 <= accumulator < 127 else accumulator)
            name = "OTC"
        else:
            raise ToolboxError(f"Step {steps}: mailbox {before} holds {instruction:03d}, which is not an instruction "
                               "(did the program run into its data?).")
        if len(trace) < 200:
            trace.append({"step": steps, "pc": before, "instruction": name, "accumulator": accumulator})
        if halted:
            break
    return {"machine code": [f"{c:03d}" for c in code], "labels": labels, "outputs": outputs, "steps": steps,
            "halted": halted, "accumulator": accumulator,
            "stopped": None if halted else f"stopped after {limit} steps (an endless loop?)",
            "trace": trace, "memory used": len(lines)}


# ---------------------------------------------------------------------------- CPU performance

@cs_operation("high", "Systems", 'cpu_performance(3.0, 1.5, 2e9, parallel_fraction=0.9, cores=8)')
def cpu_performance(clock_ghz, cpi, instructions, parallel_fraction=None, cores=None):
    """
    How fast a processor runs a program: time = instructions × cycles per instruction ÷ clock rate, the MIPS
    rating, and - for several cores - Amdahl's law, which shows how the serial part limits the speed-up however
    many cores are added. CPI can be one number or an instruction mix.

    Inputs:
        clock_ghz (float):          Clock rate in GHz.
        cpi (float | dict):         Average cycles per instruction, or a mix such as
                                    {"alu": [0.5, 1], "load": [0.3, 3], "branch": [0.2, 2]} (fraction, CPI).
        instructions (float):       Instructions the program executes.
        parallel_fraction (float | None): The fraction of the work that can run in parallel (0-1).
        cores (int | None):         The number of cores.

    Returns:
        dict: {"CPI", "cycles", "time (s)", "MIPS", "speed-up", "maximum speed-up", "efficiency"}.
    """
    clock = positive(clock_ghz, "clock_ghz") * 1e9
    if isinstance(cpi, dict):
        if not cpi:
            raise ToolboxError("The instruction mix is empty.")
        fractions = [number(v[0], f"{k} fraction") for k, v in cpi.items()]
        if abs(sum(fractions) - 1) > 1e-6:
            raise ToolboxError(f"The mix's fractions add up to {sum(fractions):g}, not 1.")
        average = sum(number(v[0], k) * positive(v[1], f"{k} CPI") for k, v in cpi.items())
    else:
        average = positive(cpi, "cpi")
    count = positive(instructions, "instructions")
    cycles = count * average
    seconds = cycles / clock
    result = {"CPI": average, "cycles": cycles, "time (s)": seconds, "MIPS": clock / (average * 1e6)}
    if parallel_fraction is not None or cores is not None:
        p = number(parallel_fraction if parallel_fraction is not None else 1.0, "parallel_fraction")
        if not 0 <= p <= 1:
            raise ToolboxError("'parallel_fraction' must be between 0 and 1.")
        n = integer(cores if cores is not None else 1, "cores", 1, 10_000_000)
        speedup = 1 / ((1 - p) + p / n)
        result.update({"cores": n, "speed-up": speedup, "parallel time (s)": seconds / speedup,
                       "efficiency": speedup / n,
                       "maximum speed-up": "unlimited" if p == 1 else 1 / (1 - p)})
    return tidy(result, 6)


# ---------------------------------------------------------------------------- caches

def _address(value, name="address"):
    """
    Read a memory address given as a number or as hex/binary text ("0x1F4", "0b1010").

    Inputs:
        value (int | str): The address.
        name (str):        Name used in error messages.

    Returns:
        int: The address.
    """
    if isinstance(value, str):
        raw = value.strip().lower()
        try:
            return int(raw, 0)
        except ValueError:
            raise ToolboxError(f"'{value}' is not an address (use a number, 0x... or 0b...).")
    return integer(value, name, 0, 2 ** 64 - 1)


@cs_operation("university", "Architecture", 'cache_simulator([0, 4, 16, 132, 232, 160, 1024, 30, 140, 3100, 180, 2180], cache_bytes=64, block_bytes=16)')
def cache_simulator(addresses, cache_bytes=64, block_bytes=16, ways=1, policy="lru", address_bits=32):
    """
    Simulate a CPU cache on a sequence of byte addresses: each address splits into tag, index (set) and offset
    bits; the cache can be direct-mapped (1 way), set-associative or fully associative, replacing the least
    recently used (LRU) or the oldest (FIFO) block. Reports every hit and miss, the hit rate and the final contents.

    Inputs:
        addresses (list[int | str]): Byte addresses, e.g. [0, 4, 16, "0x84"].
        cache_bytes (int):  Total data capacity (a power of two).
        block_bytes (int):  Bytes per block (line), a power of two.
        ways (int):         Blocks per set (1 = direct-mapped; cache_bytes / block_bytes = fully associative).
        policy (str):       lru or fifo.
        address_bits (int): Address width, for the tag/index/offset split (default 32).

    Returns:
        dict: {"tag bits", "index bits", "offset bits", "accesses": [...], "hits", "misses", "hit rate", "sets"}.
    """
    if not isinstance(addresses, (list, tuple)) or not addresses or len(addresses) > 100_000:
        raise ToolboxError("'addresses' must be a list of 1 to 100,000 addresses.")
    size = integer(cache_bytes, "cache_bytes", 1, 2 ** 40)
    block = integer(block_bytes, "block_bytes", 1, 2 ** 20)
    associativity = integer(ways, "ways", 1, 1 << 20)
    rule = pick(["lru", "fifo"], policy, "policy")
    width = integer(address_bits, "address_bits", 4, 64)
    for name, v in (("cache_bytes", size), ("block_bytes", block), ("ways", associativity)):
        if v & (v - 1):
            raise ToolboxError(f"'{name}' must be a power of two, got {v}.")
    blocks = size // block
    if blocks < 1 or blocks % associativity:
        raise ToolboxError("The cache must hold a whole number of sets: cache_bytes / block_bytes must be a multiple "
                           "of ways.")
    sets = blocks // associativity
    offset_bits, index_bits = int(math.log2(block)), int(math.log2(sets))
    tag_bits = width - offset_bits - index_bits
    if tag_bits < 0:
        raise ToolboxError("The address is too narrow for this cache.")
    contents = [[] for _ in range(sets)]                # each set: list of tags, most recent / newest last
    accesses, hits = [], 0
    for raw in addresses:
        address = _address(raw)
        if address >= 2 ** width:
            raise ToolboxError(f"Address {raw} does not fit in {width} bits.")
        block_number = address // block
        index, tag = block_number % sets, block_number // sets
        line = contents[index]
        hit = tag in line
        evicted = None
        if hit:
            hits += 1
            if rule == "lru":
                line.remove(tag)
                line.append(tag)
        else:
            if len(line) == associativity:
                evicted = line.pop(0)
            line.append(tag)
        if len(accesses) < 500:
            accesses.append({"address": address, "block": block_number, "set": index, "tag": tag,
                             "result": "hit" if hit else "miss",
                             "evicted tag": evicted})
    total = len(addresses)
    return tidy({"sets": sets, "ways": associativity, "blocks": blocks, "tag bits": tag_bits,
                 "index bits": index_bits, "offset bits": offset_bits, "accesses": accesses, "hits": hits,
                 "misses": total - hits, "hit rate": hits / total,
                 "final contents": {str(i): line for i, line in enumerate(contents) if line}})


INSTRUCTION = re.compile(r"\s*(\w+)\s+(\$?\w+)\s*,\s*(?:(-?\d+)\s*\(\s*(\$?\w+)\s*\)|(\$?\w+)(?:\s*,\s*(\$?\w+|-?\d+))?)\s*")


@cs_operation("university", "Architecture", 'pipeline_hazards(["lw r1, 0(r2)", "add r3, r1, r4", "sub r5, r3, r6", "sw r5, 4(r2)"])')
def pipeline_hazards(instructions, forwarding=True):
    """
    Run instructions through the classic 5-stage RISC pipeline (IF, ID, EX, MEM, WB): find the read-after-write
    data hazards, the stall cycles they cause with or without forwarding (a load followed by its use still costs
    one stall), the total cycles, the speed-up over an unpipelined processor and the pipeline diagram.

    Inputs:
        instructions (list[str]): MIPS/RISC-V style lines: "add r1, r2, r3", "addi r1, r2, 5", "lw r1, 8(r2)",
                                  "sw r1, 8(r2)", "beq r1, r2, label" (branches are treated as reading only).
        forwarding (bool):        Whether results are forwarded (bypassed) between stages.

    Returns:
        dict: {"hazards", "stalls", "cycles", "unpipelined cycles", "speed-up", "CPI", "diagram"}.
    """
    if not isinstance(instructions, (list, tuple)) or not instructions or len(instructions) > 200:
        raise ToolboxError("'instructions' must be a list of 1 to 200 instructions.")
    parsed = []
    for raw in instructions:
        match = INSTRUCTION.fullmatch(text(raw, "instruction"))
        if not match:
            raise ToolboxError(f"I can't read '{raw}'. Write e.g. add r1, r2, r3 or lw r1, 8(r2).")
        op = match.group(1).lower()
        first = match.group(2)
        if match.group(3) is not None:                        # memory form: op rt, offset(rs)
            base = match.group(4)
            if op.startswith("s"):                            # store: reads both, writes nothing
                parsed.append((raw, op, None, [first, base]))
            else:
                parsed.append((raw, op, first, [base]))
        else:
            second, third = match.group(5), match.group(6)
            sources = [r for r in (second, third) if r is not None and not re.fullmatch(r"-?\d+", r)]
            if op.startswith("b"):                            # branch: reads its two registers, the rest is a label
                parsed.append((raw, op, None, [first, second]))
            else:
                parsed.append((raw, op, first, sources))
    zero = ("r0", "x0", "$zero", "$0")
    fetch, decode, hazards, stalls_each = [], [], [], []      # cycles (from 1) of each instruction's IF and ID
    for j, (raw, op, dest, sources) in enumerate(parsed):
        earliest = 2 if j == 0 else decode[j - 1] + 1          # in order: one cycle after the previous decode
        need = earliest
        for register in dict.fromkeys(sources):               # each source's newest earlier producer counts
            producer = next((i for i in range(j - 1, -1, -1) if parsed[i][2] == register), None)
            if producer is None or register in zero:
                continue
            is_load = parsed[producer][1].startswith("l")
            if forwarding:
                ready = decode[producer] + (2 if is_load else 1)    # load: after MEM; ALU: after EX
            else:
                ready = decode[producer] + 3                         # written in WB, read in ID the same cycle
            if ready > earliest:
                hazards.append({"between": [producer + 1, j + 1], "register": register,
                                "kind": "load-use" if is_load else "read after write",
                                "stalls": ready - earliest})
            need = max(need, ready)
        fetch.append(earliest - 1)
        decode.append(need)
        stalls_each.append(need - earliest)
    total_stalls = sum(stalls_each)
    cycles = decode[-1] + 3
    unpipelined = 5 * len(parsed)
    diagram = []
    for j, (raw, *_rest) in enumerate(parsed):
        row = ["  "] * cycles
        row[fetch[j] - 1] = "IF"
        for c in range(fetch[j] + 1, decode[j]):               # stall bubbles while it waits to decode
            row[c - 1] = "--"
        for offset, stage in enumerate(("ID", "EX", "ME", "WB")):
            row[decode[j] - 1 + offset] = stage
        diagram.append(f"{raw:<18} " + " ".join(row))
    return tidy({"forwarding": bool(forwarding), "hazards": hazards, "stalls": total_stalls, "cycles": cycles,
                 "unpipelined cycles": unpipelined, "speed-up": unpipelined / cycles,
                 "CPI": cycles / len(parsed), "ideal cycles": 4 + len(parsed), "diagram": diagram}, 6)


# ---------------------------------------------------------------------------- operating systems

def _processes(processes):
    """
    Read a list of processes for scheduling.

    Inputs:
        processes (list): [{"name", "arrival", "burst", "priority"}] or [name, arrival, burst(, priority)] rows.

    Returns:
        list[dict]: The processes with name, arrival, burst and priority.
    """
    if not isinstance(processes, (list, tuple)) or not processes or len(processes) > 500:
        raise ToolboxError("'processes' must be a list of 1 to 500 processes.")
    out = []
    for index, p in enumerate(processes):
        if isinstance(p, dict):
            name, arrival, burst, priority = p.get("name", f"P{index + 1}"), p.get("arrival", 0), p.get("burst"), \
                p.get("priority", 0)
        elif isinstance(p, (list, tuple)) and len(p) in (3, 4):
            name, arrival, burst = p[0], p[1], p[2]
            priority = p[3] if len(p) == 4 else 0
        else:
            raise ToolboxError("Each process must be {\"name\", \"arrival\", \"burst\"} or [name, arrival, burst].")
        out.append({"name": str(name), "arrival": positive(arrival, f"{name} arrival", allow_zero=True),
                    "burst": positive(burst, f"{name} burst"), "priority": number(priority, f"{name} priority"),
                    "order": index})
    return out


@cs_operation("university", "Operating systems", 'cpu_scheduling([["P1", 0, 24], ["P2", 0, 3], ["P3", 0, 3]], "rr", quantum=4)')
def cpu_scheduling(processes, algorithm="fcfs", quantum=2):
    """
    Schedule processes on one CPU and compare: first come first served, shortest job first, shortest remaining
    time first (preemptive SJF), round robin with a time quantum, and priority scheduling (lower number = more
    important; preemptive or not). Gives the Gantt chart and each process's completion, turnaround, waiting and
    response times, with the averages.

    Inputs:
        processes (list): [name, arrival, burst(, priority)] rows or dicts with those keys.
        algorithm (str):  fcfs, sjf, srtf, rr, priority or priority_preemptive.
        quantum (float):  The round-robin time slice.

    Returns:
        dict: {"gantt": [[name, start, end]], "processes": [...], "average waiting", "average turnaround",
        "average response", "context switches"}.
    """
    procs = _processes(processes)
    kind = pick(["fcfs", "sjf", "srtf", "rr", "priority", "priority_preemptive"], algorithm, "algorithm")
    slice_ = positive(quantum, "quantum")
    remaining = {p["name"]: p["burst"] for p in procs}
    if len(remaining) != len(procs):
        raise ToolboxError("Process names must be different.")
    first_run, finish, gantt = {}, {}, []
    time = min(p["arrival"] for p in procs)

    def run(name, start, end):
        """
        Record a slice of CPU time on the Gantt chart (merging with the previous slice of the same process).

        Inputs:
            name (str):  The process (or "idle").
            start (float): Start time.
            end (float):   End time.

        Returns:
            None.
        """
        if end <= start:
            return
        if gantt and gantt[-1][0] == name and abs(gantt[-1][2] - start) < 1e-9:
            gantt[-1][2] = end
        else:
            gantt.append([name, start, end])
        if name != "idle":
            first_run.setdefault(name, start)

    if kind == "rr":
        queue, arrived = [], set()
        pending = sorted(procs, key=lambda p: (p["arrival"], p["order"]))

        def admit(until):
            """
            Put processes that have arrived by a time at the back of the ready queue.

            Inputs:
                until (float): The time.

            Returns:
                None.
            """
            for p in pending:
                if p["name"] not in arrived and p["arrival"] <= until + 1e-12:
                    arrived.add(p["name"])
                    queue.append(p["name"])

        admit(time)
        while len(finish) < len(procs):
            if not queue:
                nxt = min(p["arrival"] for p in pending if p["name"] not in arrived)
                run("idle", time, nxt)
                time = nxt
                admit(time)
                continue
            name = queue.pop(0)
            used = min(slice_, remaining[name])
            run(name, time, time + used)
            time += used
            remaining[name] -= used
            admit(time)                                   # new arrivals join before the preempted process
            if remaining[name] > 1e-12:
                queue.append(name)
            else:
                finish[name] = time
    else:
        preemptive = kind in ("srtf", "priority_preemptive")
        while len(finish) < len(procs):
            ready = [p for p in procs if p["arrival"] <= time + 1e-12 and p["name"] not in finish]
            if not ready:
                nxt = min(p["arrival"] for p in procs if p["name"] not in finish)
                run("idle", time, nxt)
                time = nxt
                continue
            if kind == "fcfs":
                key = lambda p: (p["arrival"], p["order"])
            elif kind in ("sjf", "srtf"):
                key = lambda p: (remaining[p["name"]], p["arrival"], p["order"])
            else:
                key = lambda p: (p["priority"], p["arrival"], p["order"])
            chosen = min(ready, key=key)["name"]
            if preemptive:
                future = [p["arrival"] for p in procs if p["arrival"] > time + 1e-12 and p["name"] not in finish]
                end = min([time + remaining[chosen]] + future)
            else:
                end = time + remaining[chosen]
            run(chosen, time, end)
            remaining[chosen] -= end - time
            time = end
            if remaining[chosen] <= 1e-12:
                finish[chosen] = time
    rows = []
    for p in procs:
        turnaround = finish[p["name"]] - p["arrival"]
        rows.append({"name": p["name"], "arrival": p["arrival"], "burst": p["burst"],
                     "completion": finish[p["name"]], "turnaround": turnaround, "waiting": turnaround - p["burst"],
                     "response": first_run[p["name"]] - p["arrival"]})
    n = len(rows)
    switches = sum(1 for a, b in zip(gantt, gantt[1:]) if a[0] != b[0] and "idle" not in (a[0], b[0]))
    return tidy({"algorithm": kind, "gantt": gantt, "processes": rows,
                 "average waiting": sum(r["waiting"] for r in rows) / n,
                 "average turnaround": sum(r["turnaround"] for r in rows) / n,
                 "average response": sum(r["response"] for r in rows) / n, "context switches": switches,
                 "throughput (per unit time)": n / (max(finish.values()) - min(p["arrival"] for p in procs))}, 6)


@cs_operation("university", "Operating systems", 'page_replacement([7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1], 3, "lru")')
def page_replacement(references, frames, algorithm="all"):
    """
    Simulate virtual-memory page replacement on a reference string: FIFO, LRU, the optimal algorithm (OPT,
    which looks into the future and sets the lower bound) and clock (second chance), with the frames after each
    reference, the page faults and the hit ratio. With "all", compares them - and FIFO with one more frame,
    to show Belady's anomaly when more frames give more faults.

    Inputs:
        references (list[int]): The pages referenced, in order.
        frames (int):           Physical frames available (1-1000).
        algorithm (str):        fifo, lru, opt, clock or all.

    Returns:
        dict: {"faults", "hit ratio", "steps"} for one algorithm, or {"faults": {...}, "belady's anomaly"}.
    """
    pages = int_list(references, "references", 1, 100_000, 0)
    k = integer(frames, "frames", 1, 1000)
    kind = pick(["fifo", "lru", "opt", "clock", "all"], algorithm, "algorithm")

    def simulate(method, size, record):
        """
        Run one replacement algorithm.

        Inputs:
            method (str):  fifo, lru, opt or clock.
            size (int):    Frames.
            record (bool): Keep the step-by-step frames.

        Returns:
            tuple: (faults, steps).
        """
        memory, faults, steps = [], 0, []
        used, hand = {}, 0                            # clock reference bits and hand position
        for t, page in enumerate(pages):
            fault, victim = page not in memory, None
            if not fault:
                if method == "lru":
                    memory.remove(page)
                    memory.append(page)
                used[page] = 1
            else:
                faults += 1
                if len(memory) < size:
                    memory.append(page)
                    used[page] = 1
                elif method in ("fifo", "lru"):
                    victim = memory.pop(0)
                    memory.append(page)
                elif method == "opt":
                    future = pages[t + 1:]
                    victim = max(memory, key=lambda q: future.index(q) if q in future else len(future) + 1)
                    memory[memory.index(victim)] = page
                else:
                    while used.get(memory[hand], 0):
                        used[memory[hand]] = 0
                        hand = (hand + 1) % size
                    victim = memory[hand]
                    memory[hand] = page
                    used[page] = 1
                    hand = (hand + 1) % size
            if record and len(steps) < 500:
                steps.append({"page": page, "frames": list(memory), "fault": fault, "replaced": victim})
        return faults, steps

    if kind == "all":
        faults = {m: simulate(m, k, False)[0] for m in ("fifo", "lru", "opt", "clock")}
        more = simulate("fifo", k + 1, False)[0]
        return {"faults": faults, "frames": k, "references": len(pages),
                f"fifo with {k + 1} frames": more, "belady's anomaly": more > faults["fifo"],
                "best": min(faults, key=faults.get)}
    faults, steps = simulate(kind, k, True)
    return tidy({"algorithm": kind, "frames": k, "faults": faults, "hits": len(pages) - faults,
                 "hit ratio": (len(pages) - faults) / len(pages), "steps": steps})


@cs_operation("university", "Operating systems",
              'bankers_algorithm([3, 3, 2], [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]], '
              '[[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]], request=[1, [1, 0, 2]])')
def bankers_algorithm(available, maximum, allocation, request=None):
    """
    Dijkstra's banker's algorithm for deadlock avoidance: from what each process holds and may still need, find a
    safe sequence in which every process can finish - or show that the state is unsafe - and decide whether a
    resource request can be granted safely.

    Inputs:
        available (list[int]):        Free instances of each resource type.
        maximum (list[list[int]]):    Each process's maximum claim.
        allocation (list[list[int]]): What each process holds now.
        request (list | None):        [process number (from 0), [amounts]] to test.

    Returns:
        dict: {"need", "safe", "safe sequence", "steps", "request"}.
    """
    free = int_list(available, "available", 1, 50, 0)
    if not isinstance(maximum, (list, tuple)) or not isinstance(allocation, (list, tuple)) or \
            len(maximum) != len(allocation) or not maximum or len(maximum) > 200:
        raise ToolboxError("'maximum' and 'allocation' must be lists of the same number of processes (1-200).")
    m = len(free)
    claim = [int_list(row, f"maximum[{i}]", m, m, 0) for i, row in enumerate(maximum)]
    held = [int_list(row, f"allocation[{i}]", m, m, 0) for i, row in enumerate(allocation)]
    need = [[c - h for c, h in zip(cr, hr)] for cr, hr in zip(claim, held)]
    for i, row in enumerate(need):
        if any(v < 0 for v in row):
            raise ToolboxError(f"P{i} holds more than its maximum claim.")

    def safety(work, alloc, needs):
        """
        The safety algorithm.

        Inputs:
            work (list[int]):     Available resources.
            alloc (list[list]):   Allocations.
            needs (list[list]):   Remaining needs.

        Returns:
            tuple: (safe, sequence, steps).
        """
        work, done, sequence, steps = list(work), [False] * len(alloc), [], []
        progress = True
        while progress:
            progress = False
            for i in range(len(alloc)):
                if not done[i] and all(n <= w for n, w in zip(needs[i], work)):
                    work = [w + a for w, a in zip(work, alloc[i])]
                    done[i] = True
                    sequence.append(f"P{i}")
                    steps.append({"process": f"P{i}", "need": needs[i], "work after": list(work)})
                    progress = True
        return all(done), sequence, steps

    safe, sequence, steps = safety(free, held, need)
    result = {"need": need, "safe": safe, "safe sequence": sequence if safe else None, "steps": steps}
    if not safe:
        result["stuck"] = [f"P{i}" for i in range(len(held)) if f"P{i}" not in sequence]
    if request is not None:
        if not isinstance(request, (list, tuple)) or len(request) != 2:
            raise ToolboxError("'request' must be [process number, [amounts]].")
        i = integer(request[0], "request process", 0, len(held) - 1)
        amounts = int_list(request[1], "request amounts", m, m, 0)
        if any(a > n for a, n in zip(amounts, need[i])):
            verdict = {"granted": False, "reason": f"P{i} asks for more than its remaining need {need[i]}"}
        elif any(a > f for a, f in zip(amounts, free)):
            verdict = {"granted": False, "reason": "not enough resources free now - P{} must wait".format(i)}
        else:
            new_free = [f - a for f, a in zip(free, amounts)]
            new_held = [list(r) for r in held]
            new_need = [list(r) for r in need]
            new_held[i] = [h + a for h, a in zip(held[i], amounts)]
            new_need[i] = [n - a for n, a in zip(need[i], amounts)]
            ok, seq, _ = safety(new_free, new_held, new_need)
            verdict = {"granted": ok, "safe sequence after": seq if ok else None,
                       "reason": "the new state is safe" if ok else "granting it would make the state unsafe - "
                                                                    f"P{i} must wait"}
        result["request"] = {"process": f"P{i}", "amounts": amounts, **verdict}
    return result


@cs_operation("university", "Operating systems", 'address_translation(0x3A7F, 4096, {"0": 5, "1": 9, "2": 1, "3": 7})')
def address_translation(address, page_size, page_table, tlb_hit_ratio=None, memory_ns=100, tlb_ns=20):
    """
    Translate a virtual address with paging: split it into page number and offset, look the page up in the page
    table to get the frame, and form the physical address (or report a page fault). Optionally the effective
    memory access time with a TLB of a given hit ratio.

    Inputs:
        address (int | str):      The virtual address (a number, "0x..." or "0b...").
        page_size (int):          Bytes per page, a power of two (e.g. 4096).
        page_table (dict | list): Page number -> frame number (a list is indexed by page; None = not in memory).
        tlb_hit_ratio (float | None): Fraction of lookups found in the TLB (0-1).
        memory_ns (float):        One memory access, in ns.
        tlb_ns (float):           One TLB lookup, in ns.

    Returns:
        dict: {"page", "offset", "offset bits", "frame", "physical address", "page fault", "effective access time"}.
    """
    virtual = _address(address)
    size = integer(page_size, "page_size", 1, 2 ** 40)
    if size & (size - 1):
        raise ToolboxError("'page_size' must be a power of two.")
    offset_bits = int(math.log2(size))
    page, offset = divmod(virtual, size)
    if isinstance(page_table, dict):
        table = {int(k): v for k, v in page_table.items()}
    elif isinstance(page_table, (list, tuple)):
        table = dict(enumerate(page_table))
    else:
        raise ToolboxError("'page_table' must map page numbers to frame numbers.")
    frame = table.get(page)
    result = {"virtual address": virtual, "virtual (hex)": hex(virtual), "page": page, "offset": offset,
              "offset bits": offset_bits, "page fault": frame is None}
    if frame is not None:
        physical = integer(frame, "frame", 0) * size + offset
        result.update({"frame": frame, "physical address": physical, "physical (hex)": hex(physical)})
    else:
        result["what happens"] = ("page fault: the OS finds the page on disk, loads it into a free (or freed) frame, "
                                  "updates the page table and restarts the instruction")
    if tlb_hit_ratio is not None:
        h = number(tlb_hit_ratio, "tlb_hit_ratio")
        if not 0 <= h <= 1:
            raise ToolboxError("'tlb_hit_ratio' must be between 0 and 1.")
        mem, tlb = positive(memory_ns, "memory_ns"), positive(tlb_ns, "tlb_ns", allow_zero=True)
        result["effective access time (ns)"] = h * (tlb + mem) + (1 - h) * (tlb + 2 * mem)
    return tidy(result)


@cs_operation("university", "Operating systems", 'disk_scheduling([98, 183, 37, 122, 14, 124, 65, 67], 53, "sstf")')
def disk_scheduling(requests, head, algorithm="all", cylinders=200, direction="up"):
    """
    Order disk requests to reduce head movement: FCFS, shortest seek time first (SSTF), SCAN (the elevator, to
    the end of the disk), C-SCAN (one direction only, then jump back), LOOK and C-LOOK (turn at the last request).
    Gives the service order and the total cylinders moved (a C-SCAN / C-LOOK jump back is counted).

    Inputs:
        requests (list[int]): Cylinder numbers waiting.
        head (int):           Where the head is now.
        algorithm (str):      fcfs, sstf, scan, cscan, look, clook or all.
        cylinders (int):      Number of cylinders (0 to cylinders-1).
        direction (str):      up (towards higher cylinders) or down, for SCAN, C-SCAN, LOOK and C-LOOK.

    Returns:
        dict: {"order", "movement"} or {"movement": {each algorithm}} for all.
    """
    size = integer(cylinders, "cylinders", 2, 10 ** 7)
    queue = int_list(requests, "requests", 1, 10_000, 0, size - 1)
    start = integer(head, "head", 0, size - 1)
    way = pick(["up", "down"], direction, "direction")
    kind = pick(["fcfs", "sstf", "scan", "cscan", "look", "clook", "all"], algorithm, "algorithm")

    def schedule(method):
        """
        The service order (with end-of-disk stops for SCAN and C-SCAN) for one algorithm.

        Inputs:
            method (str): The algorithm.

        Returns:
            list[int]: The head positions visited, after the start.
        """
        if method == "fcfs":
            return list(queue)
        if method == "sstf":
            left, position, out = list(queue), start, []
            while left:
                nearest = min(left, key=lambda c: (abs(c - position), c))
                left.remove(nearest)
                out.append(nearest)
                position = nearest
            return out
        up = sorted(c for c in queue if c >= start)
        down = sorted((c for c in queue if c < start), reverse=True)
        if way == "down":
            up, down = sorted((c for c in queue if c <= start), reverse=True), sorted(c for c in queue if c > start)
        edge_first, edge_other = (size - 1, 0) if way == "up" else (0, size - 1)
        if method == "scan":
            return up + ([edge_first] if down and (not up or up[-1] != edge_first) else []) + down
        if method == "look":
            return up + down
        wrap = sorted(down) if way == "up" else sorted(down, reverse=True)
        if method == "cscan":
            return up + ([edge_first, edge_other] if wrap else []) + wrap
        return up + wrap                                       # C-LOOK

    def movement(path):
        """
        Total cylinders moved along a path from the start.

        Inputs:
            path (list[int]): Positions visited.

        Returns:
            int: The distance.
        """
        total, position = 0, start
        for c in path:
            total += abs(c - position)
            position = c
        return total

    if kind == "all":
        return {"head": start, "movement": {m: movement(schedule(m)) for m in
                                            ("fcfs", "sstf", "scan", "cscan", "look", "clook")}}
    path = schedule(kind)
    return {"algorithm": kind, "head": start, "order": [c for c in path if c in queue or kind == "fcfs"],
            "path": path, "movement": movement(path)}


# ---------------------------------------------------------------------------- platforms and distributed systems

@cs_operation("university", "Platforms", 'iot_battery_life(2000, active_ma=20, sleep_ma=0.005, active_seconds=2, period_seconds=600)')
def iot_battery_life(capacity_mah, active_ma, sleep_ma, active_seconds, period_seconds, usable=0.8):
    """
    How long a battery-powered sensor lasts when it wakes up, works briefly and sleeps (duty cycling, as in
    IoT devices): the average current, the duty cycle and the battery life - showing that sleep current and
    wake-up frequency, not just active current, decide it.

    Inputs:
        capacity_mah (float):  Battery capacity in mAh.
        active_ma (float):     Current while awake (sensing, radio) in mA.
        sleep_ma (float):      Current while asleep in mA (e.g. 0.005 = 5 µA).
        active_seconds (float): Time awake in each cycle.
        period_seconds (float): Time between wake-ups (the whole cycle).
        usable (float):        Fraction of the capacity really usable (default 0.8, for temperature and ageing).

    Returns:
        dict: {"duty cycle (%)", "average current (mA)", "life (hours)", "life (days)", "life (years)", "share"}.
    """
    capacity = positive(capacity_mah, "capacity_mah")
    awake, asleep = positive(active_ma, "active_ma"), positive(sleep_ma, "sleep_ma", allow_zero=True)
    on, period = positive(active_seconds, "active_seconds"), positive(period_seconds, "period_seconds")
    if on > period:
        raise ToolboxError("'active_seconds' cannot be longer than the whole period.")
    fraction = number(usable, "usable")
    if not 0 < fraction <= 1:
        raise ToolboxError("'usable' must be between 0 and 1.")
    average = (awake * on + asleep * (period - on)) / period
    hours = capacity * fraction / average
    active_share = awake * on / (average * period)
    return tidy({"duty cycle (%)": 100 * on / period, "average current (mA)": average, "life (hours)": hours,
                 "life (days)": hours / 24, "life (years)": hours / 24 / 365.25,
                 "share": {"awake (%)": 100 * active_share, "asleep (%)": 100 * (1 - active_share)}}, 5)


@cs_operation("university", "Distributed and parallel",
              'vector_clocks(["A: send m1 to B", "B: local", "B: receive m1", "B: send m2 to C", "A: local", "C: receive m2"])')
def vector_clocks(events, compare=None):
    """
    Timestamp events in a distributed system with Lamport clocks and vector clocks: each process counts its own
    events, and a message carries the sender's clock, which the receiver merges. Vector clocks then tell exactly
    which events happened before others and which are concurrent (Lamport clocks alone cannot).

    Inputs:
        events (list[str]): In the order they occur, "P: local", "P: send <message> to Q" or "Q: receive <message>".
        compare (list | None): Two event numbers (from 1) to compare.

    Returns:
        dict: {"processes", "events": [{"number", "event", "lamport", "vector"}], "comparison"}.
    """
    if not isinstance(events, (list, tuple)) or not events or len(events) > 2000:
        raise ToolboxError("'events' must be a list of 1 to 2000 events such as \"A: local\".")
    parsed = []
    for raw in events:
        match = re.fullmatch(r"\s*(\w+)\s*:\s*(local|internal|send|receive|recv)\s*(\w+)?(?:\s+to\s+(\w+))?\s*",
                             text(raw, "event"), re.I)
        if not match:
            raise ToolboxError(f"I can't read '{raw}'. Use 'P: local', 'P: send m1 to Q' or 'Q: receive m1'.")
        kind = match.group(2).lower().replace("internal", "local").replace("recv", "receive")
        if kind != "local" and not match.group(3):
            raise ToolboxError(f"'{raw}': name the message, e.g. 'P: send m1 to Q'.")
        parsed.append((match.group(1), kind, match.group(3), match.group(4)))
    names = []
    for p, _, _, to in parsed:
        for n in (p, to):
            if n and n not in names:
                names.append(n)
    vector = {p: [0] * len(names) for p in names}
    lamport = {p: 0 for p in names}
    messages, rows = {}, []
    for number_, (p, kind, message, to) in enumerate(parsed, 1):
        i = names.index(p)
        if kind == "receive":
            if message not in messages:
                raise ToolboxError(f"Event {number_}: {p} receives {message}, which has not been sent yet.")
            sent_vector, sent_lamport, receiver = messages.pop(message)
            if receiver and receiver != p:
                raise ToolboxError(f"Event {number_}: {message} was sent to {receiver}, not {p}.")
            vector[p] = [max(a, b) for a, b in zip(vector[p], sent_vector)]
            lamport[p] = max(lamport[p], sent_lamport)
        vector[p][i] += 1
        lamport[p] += 1
        if kind == "send":
            if message in messages:
                raise ToolboxError(f"Event {number_}: the message name {message} is already in flight.")
            messages[message] = (list(vector[p]), lamport[p], to)
        rows.append({"number": number_, "event": f"{p}: {kind}" + (f" {message}" if message else "") +
                     (f" to {to}" if to else ""), "lamport": lamport[p], "vector": list(vector[p])})
    result = {"processes": names, "events": rows, "messages never received": sorted(messages)}
    if compare is not None:
        if not isinstance(compare, (list, tuple)) or len(compare) != 2:
            raise ToolboxError("'compare' must be two event numbers.")
        a, b = (integer(c, "compare", 1, len(rows)) for c in compare)
        va, vb = rows[a - 1]["vector"], rows[b - 1]["vector"]
        if va == vb:
            relation = "the same event"
        elif all(x <= y for x, y in zip(va, vb)):
            relation = f"event {a} happened before event {b}"
        elif all(y <= x for x, y in zip(va, vb)):
            relation = f"event {b} happened before event {a}"
        else:
            relation = f"events {a} and {b} are concurrent (neither could have influenced the other)"
        result["comparison"] = relation
    return result
