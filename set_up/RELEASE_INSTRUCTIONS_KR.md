배포용 패키지 생성 및 전달 안내 (한국어)

목표
- 다른 Windows PC에서 바로 설치할 수 있도록 `dist_release` 폴더 또는 `PresentationCoach_Release.zip` 파일을 만듭니다.

사전 조건
- 소스가 최신 상태로 커밋되어 있어야 합니다.
- 빌드 머신(패키지 생성 머신)에는 Node.js와 Python이 설치되어 있어야 합니다.
- 인터넷 연결이 있어야 pip 및 npm 패키지 설치가 가능합니다 (오프라인 설치를 원하면 `.venv` 포함 옵션 사용).

자동화 스크립트
- `prepare_release.bat` : 전체 빌드 및 패키지 조립(루트 폴더에 생성)
- `zip_release.bat` : `dist_release` 폴더를 `PresentationCoach_Release.zip`로 압축
- `clean_release.bat` : 생성된 `dist_release` 및 zip 파일 삭제

단계
1. 루트 폴더에서 `prepare_release.bat` 실행:

```bat
cd C:\경로\to\0415
prepare_release.bat
```

스크립트는 내부적으로 `project\packaging\create_dist_package.bat`를 호출하며, 필요 시 프런트엔드 빌드와 가상환경 생성을 수행합니다.

2. (선택) ZIP 파일 생성:

```bat
zip_release.bat
```

3. 결과물 전달:
- `dist_release` 폴더 전체를 복사해서 전달하거나, `PresentationCoach_Release.zip`을 전달합니다.

수신자(설치 대상) 안내
- 전달받은 `dist_release` 폴더를 임의의 폴더(예: `C:\Program Files\PresentationCoach` 또는 `C:\Users\User\PresentationCoach`)로 복사합니다.
- 복사 후, 설치 대상 PC에서 `setup_venv.bat`를 관리자 권한으로 실행하여 가상환경 및 의존성을 설치합니다.
- 설치가 완료되면 `run_app.bat`를 실행하여 서버를 띄우고 `http://localhost:8000` 으로 접속하세요.

문제 발생 시 확인사항
- `setup_venv.log` 파일이 생성되어 있다면 우선 해당 로그를 확인하세요.
- `setup_venv.log`에 의존성 설치 오류가 보이면 Visual C++ Build Tools 설치 여부를 확인하세요.
- `npm run build` 관련 오류는 `project\frontend` 폴더에서 로그를 확인하세요.

도움이 필요하면 로그 파일을 보내주시면 원인 분석을 도와드리겠습니다.
