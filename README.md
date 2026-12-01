# mcp-server

## 미분과 적분 도구

- `differentiate(expression, x, h=1e-5)`: `x`에서의 미분값을 중앙차분으로 근사합니다.
- `integrate(expression, a, b, steps=1000)`: `[a, b]` 구간의 정적분을 복합 Simpson 법칙으로 근사합니다. `steps`는 2~10000의 짝수여야 합니다.

수식의 변수는 `x`이며 `x**2 + sin(x)`처럼 입력합니다. `+`, `-`, `*`, `/`, `**`, `%` 연산과 `sin`, `cos`, `tan`, `exp`, `log`, `sqrt` 등의 기본 수학 함수, `pi`, `e`, `tau` 상수를 지원합니다. 수식은 제한된 문법으로 계산되며 Python 코드를 실행하지 않습니다.