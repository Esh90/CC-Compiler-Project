#include <iostream>

int main() {
    int a = 0;
    int b = 0;

    std::cout << "CS-354 Lab 11 - Task 1: Loop Fusion Demo\n\n";

    // Before optimization: two separate loops
    for (int i = 0; i < 5; ++i) {
        a = i + 5;
    }
    for (int i = 0; i < 5; ++i) {
        b = i + 10;
    }

    std::cout << "Before optimization (separate loops):\n";
    std::cout << "a = " << a << ", b = " << b << "\n";

    const int before_a = a;
    const int before_b = b;

    // After optimization: loop fusion
    a = 0;
    b = 0;
    for (int i = 0; i < 5; ++i) {
        a = i + 5;
        b = i + 10;
    }

    std::cout << "After optimization (loop fusion):\n";
    std::cout << "a = " << a << ", b = " << b << "\n\n";

    if (before_a == a && before_b == b) {
        std::cout << "Result: Semantic equivalence PASSED.\n";
    } else {
        std::cout << "Result: Semantic equivalence FAILED.\n";
    }

    return 0;
}
