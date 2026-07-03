부트스트랩 설치 안내 (한국어)

목적
- 다른 컴퓨터에서 `create_dist_package`나 `setup_venv.bat`를 실행하기 전에 필요한 소프트웨어 설치 방법을 안내합니다.

필수 항목
- Node.js (권장 16+)
  - 설치: https://nodejs.org/
  - 설치 후 `node -v`와 `npm -v`로 확인하세요.

- Python 3.11+
  - 권장 설치: https://www.python.org/downloads/
  - 설치 시 "Add Python to PATH" 옵션을 체크하세요.
  - 설치 확인: `python -V` 및 `pip -V`

- Visual C++ Build Tools (Windows에서 네이티브 패키지 빌드 필요시)
  - 설치: https://visualstudio.microsoft.com/visual-cpp-build-tools/
  - 설치 후 `cl.exe` 또는 `vswhere.exe`가 사용 가능한지 확인합니다.

옵션 및 권장 사항
- Anaconda/Miniconda 사용: Windows에서 네이티브 컴파일 문제가 자주 발생하는 경우 Conda 환경을 사용하면 패키지 호환성이 더 좋습니다.
  - Miniconda: https://docs.conda.io/en/latest/miniconda.html

설치 팁
1. Node.js와 Python을 설치한 후, `check_prereqs.bat`를 실행하여 기본 항목이 정상인지 확인하세요.

```bat
cd C:\경로\to\0415
check_prereqs.bat
```

2. 만약 `cl.exe` 관련 에러가 보이면 Visual C++ Build Tools를 설치한 뒤 재시도하세요.

3. 특정 패키지(예: `mediapipe`) 설치가 계속 실패하면 Conda 환경에서 미리 빌드된 패키지를 설치하거나, 해당 패키지의 Windows 바인딩을 별도로 확보해야 합니다.

문제가 계속될 경우
- `prereq_check.log` 및 `setup_venv.log` 파일을 첨부해 주세요. 로그 분석 후 구체적 해결책을 제공합니다.
