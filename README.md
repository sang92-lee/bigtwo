# 해기의 앱 모음

앱마다 폴더가 따로 있어요. 파란 글자를 누르면 그 폴더로 가요.

## 불기둥 챔피언
- 화면과 자료: [public/trend](https://github.com/sang92-lee/bigtwo/tree/main/public/trend)
- 매일 도는 작업: [scan](https://github.com/sang92-lee/bigtwo/tree/main/scan)
- 폰에 까는 앱: [trend-app](https://github.com/sang92-lee/trend-app) (따로 있는 비공개 저장소)

## 뜨숲
- 화면: [public/tteu](https://github.com/sang92-lee/bigtwo/tree/main/public/tteu)
- 소개 화면: [public/tteusup](https://github.com/sang92-lee/bigtwo/tree/main/public/tteusup)
- 서버: [forest.js](https://github.com/sang92-lee/bigtwo/blob/main/forest.js)
- 폰에 까는 앱: [tteusup-app](https://github.com/sang92-lee/tteusup-app) (따로 있는 비공개 저장소), 설치 파일은 [public/get](https://github.com/sang92-lee/bigtwo/tree/main/public/get)

## 해기 상황판
- 화면: [public](https://github.com/sang92-lee/bigtwo/tree/main/public) 바로 아래 파일들 (`index.html`, `scenario.html`)
- 자료: `public/market.json` 하나에 금리·유가·금·VIX·공포탐욕·종목 비교·경보 단계를 담는다. 하루 두 번 맥에서 Aside로 읽어 갱신하고, 상황판과 앱이 이 파일을 읽는다.

## 같이 쓰는 것
- `worker.js` 서버, `wrangler.toml` 배포 설정
- `.github/workflows` 자동 작업 (모두 불기둥 챔피언 것)

저장소 이름 `bigtwo`는 예전 카드게임 이름이다. 예전 게임(빅투·키클롭스·국밥 전쟁·코노·허밍·머니게임)은 2026-11-20에 내렸다. git 기록에 남아 있다.
