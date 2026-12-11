# 제휴 앱 app-ads.txt 현황

허블 제휴 앱들의 app-ads.txt에 `huvleview.com, {seller_id}, DIRECT, 9941c420a660971f` 줄이 들어가 있는지 보여주는 페이지입니다. GitHub Actions가 매일 09:40(한국 시간)에 다시 확인해 `data.json`을 갱신합니다.

## 파일

- `index.html` 페이지
- `data.json` 확인 결과 (Actions가 매일 덮어씀)
- `apps.json` 확인할 앱 목록. 앱을 추가·삭제할 때는 이 파일만 고치면 됩니다.
- `check.py` 확인 스크립트
- `notify.py` 어제와 비교해 텔레그램으로 알리는 스크립트
- `.github/workflows/daily.yml` 매일 실행 설정

## 처음 설정

1. GitHub에서 새 Public 저장소를 만듭니다(예: `appads-status`).
2. 이 폴더의 파일을 모두 올립니다. `.github` 폴더도 빠짐없이 올려야 합니다.
3. Settings → Pages → Source를 "Deploy from a branch", Branch를 `main` / `(root)`로 저장합니다. 몇 분 뒤 `https://<계정>.github.io/appads-status/`에서 열립니다.
4. Settings → Actions → General → Workflow permissions를 "Read and write permissions"로 바꿉니다.
5. Actions 탭 → "app-ads.txt 매일 확인" → Run workflow로 한 번 실행해 동작을 확인합니다.

## 텔레그램 알림 설정

1. 텔레그램에서 @BotFather에게 `/newbot`을 보내 봇을 만들고, 받은 **토큰**을 복사합니다.
2. 알림 받을 곳을 정합니다.
   - 개인: 만든 봇과의 대화창에서 아무 메시지나 보냅니다.
   - 팀 그룹: 그룹에 봇을 초대한 뒤 그룹에서 `/start@봇이름`을 보냅니다.
3. 브라우저에서 `https://api.telegram.org/bot<토큰>/getUpdates`를 열어 `"chat":{"id": ...}` 값을 찾습니다. 그룹은 `-`로 시작하는 숫자입니다.
4. 저장소 Settings → Secrets and variables → Actions에서
   - Secrets에 `TELEGRAM_BOT_TOKEN`(토큰), `TELEGRAM_CHAT_ID`(채팅 ID)를 추가합니다.
   - Variables에 `PAGE_URL`(현황 페이지 주소)을 추가하면 메시지 끝에 링크가 붙습니다.
   - 변동 없는 날은 받지 않으려면 Variables에 `NOTIFY_ALWAYS` = `false`를 추가합니다.
5. Actions 탭에서 Run workflow로 실행해 메시지가 오는지 확인합니다.

토큰은 Secrets에만 넣고 파일이나 채팅에 붙여넣지 마세요. 토큰이 있으면 누구나 그 봇으로 메시지를 보낼 수 있습니다.

## 앱 추가

`apps.json`에 `{"seller_id": 번호, "name": "앱명", "package": "패키지명"}`을 추가합니다. 다음 실행부터 반영됩니다.

## 참고

- 60일 동안 저장소에 변경이 없으면 GitHub이 예약 실행을 멈춥니다. 결과가 바뀌면 커밋이 생기므로 보통은 문제없고, 멈췄다면 Actions 탭에서 다시 켜면 됩니다.
- 담당자가 직접 확인해 메모가 "담당자 확인"으로 시작하는 항목은 자동 확인이 실패해도 결과를 유지합니다.
