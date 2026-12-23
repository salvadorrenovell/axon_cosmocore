#ifdef __cplusplus
#include <type_traits>
#define __typeof__(x) std::remove_reference_t<decltype(x)>
#endif
#define __restrict__ __restrict
#define _USE_MATH_DEFINES

#define popen _popen
#define pclose _pclose
