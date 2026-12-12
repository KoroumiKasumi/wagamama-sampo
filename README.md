# wagamama-sampo

X のハッシュタグ #ワガママサーンポ のポストを毎週集めて、`posts.js` を GitHub Pages に置く仕組みです。

- 毎週日曜 12:50 と 14:30（日本時間）に GitHub Actions が X API で検索し、`posts.js` を作って GitHub Pages に置きます。
- 期間は「直前の日曜15時〜実行時」。14:30 の実行は全体を読み直して滑り込み分を足します（同じ日の読み直しは X の料金が二重にかかりません）。
- 集めた `posts.js` はリポジトリにコミットしません（履歴に残さず、Pages の公開分を毎回置き換えるだけ）。
- 写真は保存せず、X の画像 URL をそのまま使います。
- 鍵：Settings > Secrets and variables > Actions に `X_BEARER_TOKEN`。
- 手動実行：Actions > collect-sampo > Run workflow。
- 公開先：`https://<ユーザー名>.github.io/<リポジトリ名>/posts.js`
