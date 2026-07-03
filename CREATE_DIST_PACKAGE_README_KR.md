CREATE_DIST_PACKAGE 사용법 (한국어)

목적
- `create_dist_package.bat` 스크립트를 실행하여 프론트엔드 빌드, 백엔드 가상환경(.venv) 생성 및 의존성 설치를 자동으로 수행하고,
  설치 프로그램으로 묶을 수 있는 `dist_package` 폴더를 생성합니다.

사전 준비
- Windows 시스템
- Node.js 및 npm이 PATH에 설정되어 있어야 합니다 (권장: Node 16+)
- Python 3.11+ 및 python이 PATH에 설정되어 있어야 합니다
- 인터넷 연결: pip 및 npm 패키지를 다운로드하기 위해 필요합니다
- 선택사항: Inno Setup (설치 프로그램(.exe) 생성 시 필요)

단계별 사용법
1) 명령 프롬프트(cmd)를 관리자 권한으로 실행하는 것을 권장합니다.

2) 패키지 생성 스크립트 실행:

```bat
cd project\packaging
create_dist_package.bat
```

스크립트가 수행하는 작업
- `build_and_prepare.bat` 실행:
  - `project/frontend`에서 `npm install` 및 `npm run build` 실행
  - 생성된 `frontend/dist` 폴더를 `project/backend/static`으로 복사
- `setup_venv.bat` 실행:
  - `project/backend` 경로에 Python 가상환경 `.venv` 생성
  - `requirements.txt`에 있는 패키지들을 설치
- `project/packaging/dist_package` 폴더 생성 후 `project/backend` 전체(기본은 `.venv` 포함)를 복사

결과
- `project/packaging/dist_package` 폴더가 생성되고 그 안에 `backend` 폴더(및 `.venv` 포함)가 들어있습니다.
- 이 `dist_package`를 Inno Setup 스크립트(`installer.iss`)와 함께 사용해 설치 프로그램을 만들 수 있습니다.

Inno Setup으로 설치 프로그램 만들기
1. Inno Setup 다운로드 및 설치: https://jrsoftware.org/isinfo.php
2. `project/packaging` 폴더에 있는 `installer.iss` 파일을 엽니다.
3. `dist_package` 폴더가 `installer.iss`와 동일한 폴더에 있는지 확인합니다.
4. Inno Setup에서 `installer.iss`를 열고 `Compile`을 눌러 `PresentationCoach_Installer.exe`를 생성합니다.

권장 및 주의사항
- 설치 파일 크기: `.venv`와 네이티브 패키지(opencv, mediapipe 등)를 포함하면 설치 파일 크기가 매우 커질 수 있습니다.
  - 작은 설치파일을 원하면 `.venv`를 포함하지 않고, 설치 후 사용자가 자동으로 `setup_venv.bat`를 실행해 의존성을 설치하도록 할 수 있습니다.
  - 오프라인(인터넷 없는 환경) 설치를 원하면 `.venv`를 포함해야 합니다.
- 빌드/설치 테스트: 인스톨러를 만들기 전에 로컬에서 먼저 `run_app.bat`로 앱이 정상 동작하는지 확인하세요.

테스트 실행
```bat
cd project\packaging
run_app.bat
```
브라우저에서 `http://localhost:8000`에 접속해 프론트엔드가 표시되는지 확인하세요.

문제 해결 팁
- `npm` 또는 `python` 명령어를 찾을 수 없다는 오류: 해당 프로그램들이 설치되어 있고 PATH에 포함되어 있는지 확인하세요.
- `npm run build` 실패: `project/frontend` 디렉토리에서 출력되는 에러 로그를 확인하세요.
- Python 패키지 설치 실패: Windows에서 일부 패키지(opencv-python, mediapipe 등)는 Visual C++ Build Tools가 필요할 수 있습니다. 필요 시 "Build Tools for Visual Studio"를 설치하세요.

설치 실패 시 로그 확인 (중요)
- 인스톨러가 자동으로 `setup_venv.bat`를 실행하도록 설정한 경우, 설치 후 애플리케이션 폴더 안에 `setup_venv.log` 파일이 생성됩니다.
- 문제가 발생하면 해당 로그 파일을 열어 에러 원인을 확인하세요. 일반적인 원인:
  - 인터넷 연결 문제(의존성 다운로드 실패)
  - Python 바이너리 버전 불일치
  - 컴파일이 필요한 네이티브 패키지 빌드 실패(Visual C++ Build Tools 필요)

예: `setup_venv.log`에서 `ERROR: Failed building wheel for mediapipe` 같은 에러가 보이면 Visual C++ Build Tools 설치를 권장합니다.

추가 지원
- 원하시면 제가 이 환경에서 `create_dist_package.bat`를 실행해 `dist_package`를 만들어 드릴 수 있습니다(현재 환경에 `npm`·`python`이 설치되어 있으면 자동으로 수행됩니다).
- 또는 `.venv`를 포함하지 않는 간소화된 `dist_package`를 만들어 드릴 수도 있습니다.
