#include <ctime>
#include <iomanip>
#include <iostream>
#include <stdexcept>

struct RoutineResult {
    long long checksum;
    int last_a;
    int last_b;
};

RoutineResult run_before_optimization(int repetitions) {
    long long checksum = 0;
    int a = 0;
    int b = 0;

    for (int r = 0; r < repetitions; ++r) {
        for (int i = 0; i < 5; ++i) {
            a = i + 5;
        }

        for (int i = 0; i < 5; ++i) {
            b = i + 10;
        }

        checksum += (a + b);
    }

    return {checksum, a, b};
}

RoutineResult run_after_loop_fusion(int repetitions) {
    long long checksum = 0;
    int a = 0;
    int b = 0;

    for (int r = 0; r < repetitions; ++r) {
        for (int i = 0; i < 5; ++i) {
            a = i + 5;
            b = i + 10;
        }

        checksum += (a + b);
    }

    return {checksum, a, b};
}

int main() {
    const int repetitions = 1000000;

    std::cout << "CS-354 Lab 11: Loop Optimization (Loop Fusion)\n";
    std::cout << "Repetitions per routine: " << repetitions << "\n\n";

    clock_t t1 = clock();
    RoutineResult before = run_before_optimization(repetitions);
    t1 = clock() - t1;

    clock_t t2 = clock();
    RoutineResult after = run_after_loop_fusion(repetitions);
    t2 = clock() - t2;

    const double time_before = static_cast<double>(t1) / CLOCKS_PER_SEC;
    const double time_after = static_cast<double>(t2) / CLOCKS_PER_SEC;

    std::cout << "Before Optimization (two loops):\n";
    std::cout << "  last a = " << before.last_a << ", last b = " << before.last_b << "\n";
    std::cout << "  checksum = " << before.checksum << "\n";
    std::cout << "  time = " << std::fixed << std::setprecision(6) << time_before << " seconds\n\n";

    std::cout << "After Optimization (loop fusion):\n";
    std::cout << "  last a = " << after.last_a << ", last b = " << after.last_b << "\n";
    std::cout << "  checksum = " << after.checksum << "\n";
    std::cout << "  time = " << std::fixed << std::setprecision(6) << time_after << " seconds\n\n";

    if (before.checksum != after.checksum || before.last_a != after.last_a || before.last_b != after.last_b) {
        std::cerr << "Semantic check FAILED: Optimized code changed the program meaning.\n";
        return 1;
    }

    std::cout << "Semantic check PASSED: Program meaning is unchanged.\n";

    if (time_after > 0.0) {
        const double speedup = time_before / time_after;
        const double improvement = ((time_before - time_after) / time_before) * 100.0;
        std::cout << "Speedup (Before/After): " << std::fixed << std::setprecision(3) << speedup << "x\n";
        std::cout << "Time reduction: " << std::fixed << std::setprecision(2) << improvement << "%\n";
    }

    return 0;
}
