# wagamama-sampo

X のハッシュタグ #ワガママサーンポ のポストを毎週集めて、`posts.js` を GitHub Pages に置く仕組みです。

- 毎週日曜 12:50 と 14:30（日本時間）に、手元の PC のタスク スケジューラが collect-sampo を呼び出し（Run workflow と同じ）、X API で検索した `posts.js` を GitHub Pages に置きます。
- GitHub の時刻指定（cron）は 2 時間近く遅れることがあるため予備です。日曜 15:00 より前で、1 時間以内に成功した実行がないときだけ集めます（遅れて 15:00 を過ぎると、期間が切り替わって空のまとめで上書きしてしまうため）。
- 期間は「直前の日曜15時〜実行時」。14:30 の実行は全体を読み直して滑り込み分を足します（同じ日の読み直しは X の料金が二重にかかりません）。
- 集めた `posts.js` はリポジトリにコミットしません（履歴に残さず、Pages の公開分を毎回置き換えるだけ）。
- 写真は保存せず、X の画像 URL をそのまま使います。
- 鍵：Settings > Secrets and variables > Actions に `X_BEARER_TOKEN`。
- 手動実行：Actions > collect-sampo > Run workflow。
- 公開先：`https://<ユーザー名>.github.io/<リポジトリ名>/posts.js`
