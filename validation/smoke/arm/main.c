/* Uses the FPU so the build proves the hard-float library is present. */
#include <math.h>
volatile float angle = 0.5f, result;
int main(void) {
    result = sinf(angle) * 0.866f;
    for (;;) { }
}
