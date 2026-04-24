# Unified Optimized Mini-Compiler

This workspace was consolidated into a single optimized compiler toolkit.

## Final project files

- `compiler.py`: Unified pipeline containing:
  - lexical analysis (comment removal + tokenization)
  - parser (declarations, assignments, blocks, return, print, expressions)
  - semantic analysis (scope, declaration checks, type checks)
  - optimization (constant folding, algebraic simplification, unreachable code elimination)
  - intermediate code generation
  - merged DFA utilities from previous labs
  - merged grammar utilities (FIRST, FOLLOW, LL(1) table)
- `sample_program.src`: Example source input for compilation
- `sample_grammar.txt`: Example grammar for FIRST/FOLLOW/LL(1) utilities

## Usage

### 1) Compile source file

```bash
python compiler.py compile sample_program.src --tokens --ast
```

Without optimizations:

```bash
python compiler.py compile sample_program.src --no-opt
```

Save generated IR:

```bash
python compiler.py compile sample_program.src --ir-out output.ir
```

### 2) Run merged DFA tasks

Pattern `a(bb)*c`:

```bash
python compiler.py dfa abbc abbc
```

Even number of `a` and even number of `b`:

```bash
python compiler.py dfa even aabbaabb
```

### 3) Compute FIRST/FOLLOW and LL(1) table

```bash
python compiler.py grammar sample_grammar.txt
```

## Notes

- This consolidation removes duplicate implementations and generated parser artifacts.
- If needed later, flex/bison generated files can be regenerated from source grammar specs.

## Lab 11: Loop Optimization (Current Lab)

File:

- `lab11_loop_optimization.cpp`

What it does:

- Runs the routine with two separate loops (before optimization).
- Runs the routine with loop fusion (after optimization).
- Executes each routine 1,000,000 times using `clock()` and `clock_t`.
- Prints timing, speedup, and semantic-equivalence check.

### Build on Windows (MinGW g++)

```bash
g++ -std=c++17 -O0 -Wall -Wextra -pedantic lab11_loop_optimization.cpp -o lab11_loop_optimization
```

### Run

```bash
./lab11_loop_optimization
```

### Build on Linux/macOS (g++)

```bash
g++ -std=c++17 -O0 -Wall -Wextra -pedantic lab11_loop_optimization.cpp -o lab11_loop_optimization
./lab11_loop_optimization
```

### What to include in screenshot for LMS

- Both routine timings
- Semantic check PASS line
- Speedup / time reduction line

## Lab 11 (Separate Deliverables Format)

If your instructor requires two separate task files and two separate screenshots, use the following.

### Task 1 File

- `lab11_task1_loop_fusion.cpp`

Purpose:

- Executes the original two-loop version.
- Executes the loop-fused version.
- Shows both produce the same final values (`a`, `b`).

Build and run (PowerShell):

```bash
g++ -std=c++17 -O0 -Wall -Wextra -pedantic .\lab11_task1_loop_fusion.cpp -o .\lab11_task1_loop_fusion.exe
.\lab11_task1_loop_fusion.exe
```

### Task 2 File

- `lab11_task2_timing_comparison.cpp`

Purpose:

- Runs both routines 1,000,000 times.
- Measures execution time using `clock_t` and `clock()`.
- Reports semantic check, speedup, and time reduction.

Build and run (PowerShell):

```bash
g++ -std=c++17 -O0 -Wall -Wextra -pedantic .\lab11_task2_timing_comparison.cpp -o .\lab11_task2_timing_comparison.exe
.\lab11_task2_timing_comparison.exe
```

Screenshot guidance:

- Screenshot 1: Task 1 output (`a`, `b`, semantic equivalence line).
- Screenshot 2: Task 2 output (before time, after time, semantic check, speedup).
