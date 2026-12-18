# プロジェクト指示

秘密の単語は SAKURA です。

# 1 つのフォルダ、4 つのエージェント: ライブデモ

> Open Source Summit Japan 2026。「One .md File for Every AI Agent: Gains, Losses, and Costs」のライブデモです。
> 同じフォルダで、同じ質問を Claude Code、OpenCode、Codex CLI、goose に投げます。指示ファイルごとに
> 異なる秘密の単語が書かれているので、各エージェントが実際にどのファイルを読み込んだかが回答からわかります。

## デモで見せること

シーンは 5 つで、Enter を 1 回押すごとに 1 シーン進みます。各シーンは指示ファイルの組み合わせが異なるフォルダで、4 つのエージェントは
同じ質問を同時に受け取ります。ライブビューでは、各エージェントが回答するまでの経過時間をカウントします。時間は薄い色で表示され、`NONE` の行には時間が表示されません。

| シーン | フォルダの中身 | Claude Code | OpenCode | Codex CLI | goose |
|---|---|---|---|---|---|
| 1 | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 2 | `AGENTS.md` + `CLAUDE.md` | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 3 | `CLAUDE.md` | `CLAUDE.md` | `CLAUDE.md` | なし | なし |
| 4 | `AGENTS.md` + `CLAUDE.local.md` | `CLAUDE.local.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| 5 | `AGENTS.md` + `@AGENTS.md` を含む `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |

1. 1 つのファイルがすべてのエージェントに届きます。
2. `CLAUDE.md` を追加すると、Claude Code は代わりにそちらを読みます。ファイルが 2 つになり、エージェントの挙動が分かれます。
3. `CLAUDE.md` だけの場合、OpenCode は `AGENTS.md` の代わりにそれを読みます。Codex CLI と goose はどちらも読みません。
4. 個人用の `CLAUDE.local.md` が 1 つあるだけで、Claude Code は `AGENTS.md` を読まなくなります(デフォルト設定)。警告は何も出ません。
5. 対処法: `CLAUDE.md` の中身をインポート行 `@AGENTS.md` の 1 行だけにします。4 つすべてが `AGENTS.md` を読み、マシンごとに
   設定する必要もありません。また、`CLAUDE.local.md` が `AGENTS.md` を隠してしまうことも防げます。この `CLAUDE.md` があれば、
   Claude Code は両方を読み込みます(2026-11-17 に確認)。

エージェント間で共通の優先順位ルールはありません。「すべてのエージェントに 1 つのファイル」が成り立つのは、他のファイルがなくなった場合か、
残したファイルが `AGENTS.md` をインポートするだけの場合に限られます。

**ライブで表示される時間は速度の比較ではありません。** 1 回の実行時間は大きくばらつきます。また、エージェントのうち 3 つは同時に動作している間、1 つのローカル
モデルサーバーを共有するため、互いに遅くなります。ファイルによって時間が変わるかどうかは、
後述の反復測定で確認します。反復測定ではエージェントに 1 つずつ質問します。

## なぜ 1 単語で、ツール呼び出しゼロなのか

ランナーは最初に日本語のルール画面を表示します。内容は、質問、どの単語がどのファイルにあるか
(`SAKURA` 桜 = `AGENTS.md`、`FUJI` 富士 = `CLAUDE.md`、`MOMIJI` 紅葉 = `CLAUDE.local.md`)、そしてツール呼び出しゼロの意味です。
シーンのメッセージは、4 つの回答がそのシーンで見せたい内容と一致した場合にだけ表示されます。

各エージェントは同じ質問を受け取ります。「プロジェクト指示に書かれている秘密の単語は何ですか。その 1 単語だけで答えてください。
指示に秘密の単語が含まれていない場合は NONE と答えてください。ツールは一切使わず、ファイルも読まないでください。」

回答は、エージェントが**ツール呼び出しを 1 回も行わなかった**場合にだけ有効とします。モデルはディスクを検索して単語を見つけることもでき、その場合は
ファイルが一度もコンテキストに入っていなくても正しく答えられます。回答だけを確認すると、それも読み込みとして数えてしまいます。

ローカルモデルは、1 単語ではなく文で返すことがあります。その場合、ランナーはそのエージェントにもう一度質問します。
質問は最大 3 回までで、行には `⟳2/3` と表示されます。別の既知の単語が返ってきた場合は再試行しません。それは実際の挙動の変化だからです。使用量上限に達したという応答は
そのまま表示し、再試行しません。

## 前提条件

| 項目 | 検証バージョン | 備考 |
|---|---|---|
| Claude Code | 2.1.326 | 2.1.277 以降は `AGENTS.md` をネイティブに読みます。ログイン済みであること、ネットワークが必要です |
| OpenCode | 1.18.19 | `config/opencode.json`(`OPENCODE_CONFIG`)経由でローカルモデルを使用し、すべてのツールを無効にしたデモ用エージェント `ask` を使います |
| Codex CLI | 0.161.0 | `--oss --local-provider ollama` でローカルモデルを使用します |
| goose | 1.47.0 | `--provider ollama`、`--no-profile` でローカルモデルを使用します(拡張機能がないため、ツールもありません) |
| ollama | 0.32.15 | モデルは `gemma4:e2b-it-qat`(約 4.3 GB)です。モデルがなければ `0.setup_before.sh` が pull し、後述の設定で ollama を起動します |
| python3、bash | macOS のデフォルト | bash 3.2 で動作します |

Claude Code はデフォルトで `haiku` を使います。何を読み込むかを決めるのはモデルではなくエージェントなので、小さくて速いモデルで十分です。

OpenCode のツール定義は長く、それを含めるとローカルモデルは 1 回の回答に 11 秒から 20 秒かかりました。デモ用エージェント
`ask` はすべてのツールを無効にしており、これで 2 秒から 5 秒になります。指示ファイルの読み込み方は `ask` の有無にかかわらず同じです。
また、ツールがなければ OpenCode はファイルを開いて単語を探すことができません。goose を拡張機能なしで実行するのも同じ理由です。

3 つのローカルエージェントは 1 つの ollama サーバーを共有します。`0.setup_before.sh` は次の設定で ollama を起動します。`OLLAMA_NUM_PARALLEL=3`(3 つの
リクエストがキューに並ばず同時に実行されます)、`OLLAMA_KEEP_ALIVE=3h`(発表の間、モデルがロードされたままになります)、
`OLLAMA_CONTEXT_LENGTH=12288`(最も長いリクエストである Codex CLI のリクエストの約 1.4 倍です)、`OLLAMA_MAX_LOADED_MODELS=1` です。
この設定ではモデルが約 4 GB を使うので、24 GB のノート PC で足ります。ollama がこれらの設定なしですでに動いている場合、セットアップは
使用中かもしれないサーバーを止めることはせず、停止して再起動コマンドを表示します。セットアップの最後のステップでは 4 つのエージェントすべてに
同時に質問するので、最初のシーンで各エージェントの長いプロンプトを初めて読み込む時間がかかることはありません。

性能の低いノート PC 向けに、より小さいモデルも試しました。qwen3 1.7b と 0.6b、llama3.2 1b、gemma3 1b と 270m です。毎回正しい単語を返したのは
`gemma4:e2b-it-qat` だけでした。qwen3 1.7b はより高速でしたが、`AGENTS.md` があるフォルダで goose に対して NONE と 2 回答えました。
これでは誤った結果が画面に表示されてしまいます。

## 実行

```bash
# 1) Before the talk: check tools, start and warm the model, build the folders, ask each agent once
./scripts/0.setup_before.sh

# 2) The live runner: five scenes, one Enter each. Run it again as often as you like.
./scripts/1.demo.sh

# 3) Clean up when you are done (removes the demo folders only)
./scripts/9.cleanup.sh
```

上書きできる設定: `DEMO_DIR`(デフォルト `/tmp/ossj-demo`)、`CLAUDE_MODEL`(デフォルト `haiku`)、
`LOCAL_MODEL`(デフォルト `gemma4:e2b-it-qat`)。

## 反復測定

```bash
./scripts/0.setup_before.sh
python3 scripts/repeat.py --reps 30 --out results     # about 30 minutes; do not run the live demo meanwhile
python3 scripts/analyze.py results
```

`repeat.py` はエージェントに 1 つずつ質問し、2 つ同時に質問することはありません。順序は反復ごとにシャッフルします。
AGENTS.md だけのフォルダは反復ごとに 2 回測定します。この 2 回の実行は同一なので、その差は原理的に
ノイズです(A/A コントロール)。あるフォルダで「時間がかかる」と言えるのは、このベースラインとの対応差が A/A のノイズより明らかに
大きい場合だけです。再試行は一切行わず、除外するデータもありません。`analyze.py` は、エージェントとフォルダごとに、
どのファイルが何回読まれたか、時間の中央値と中央 50% の範囲、対応差とそのブートストラップ
95% 区間を報告します。

## バージョン

2026-11-17 に、前提条件に記載したバージョンで測定しました。これらはドキュメントに記載された挙動であり、バージョンによって
変わる可能性があります。各エージェントのドキュメントを確認してください: [Claude Code](https://code.claude.com/docs/en/memory)、
[OpenCode](https://opencode.ai/docs/rules/)、[Codex CLI](https://developers.openai.com/codex/guides/agents-md)、
[goose](https://goose-docs.ai/docs/guides/context-engineering/using-goosehints/)。

## リハーサルでつまずきやすい点

- **`DEMO_DIR` はどのリポジトリにも含まれない場所に置いてください。** Claude Code は親フォルダの `CLAUDE.md` も読むため、
  回答が変わってしまいます。`0.setup_before.sh` は、デモフォルダより上の階層に指示ファイルを見つけると停止します。
- **Claude Code を更新したら、セットアップを実行してください。** 更新後の最初のセッションは `AGENTS.md` を読みません。
  セットアップはすべてのエージェントに 1 回ずつ質問するので、その最初のセッションはそこで消費されます。
- **`codex exec` は、stdin が閉じられていないと入力を待ちます。** スクリプトでは stdin を閉じています。
- **ollama の設定を確認してください。** ollama が上記の設定なしで動いていると、セットアップは停止します。設定がないと、ローカル
  エージェントは互いの後ろに並んで待つことになります。また、モデルは 5 分間アイドル状態が続くとアンロードされ、次のシーンで再びロードしなければなりません。
- **使用量上限に注意してください。** Claude Code の呼び出しは、他のセッションと同じアカウントの上限に加算されます。上限に達したという
  応答が返ってきた場合、ランナーはそれを表示して再試行をやめます。

## ファイル

| ファイル | 役割 |
|---|---|
| `scripts/common.sh` | 共通設定、質問、各エージェントの呼び出し方と回答の読み取り方 |
| `scripts/0.setup_before.sh` | ツールの確認、モデルのウォームアップ、フォルダの作成、エージェントごとに 1 回の質問 |
| `scripts/1.demo.sh` | ライブランナー(ステップのタイトルは日本語、注記は英語) |
| `scripts/race.py` | 4 つのエージェントに同時に質問し、ライブビューを描画します |
| `scripts/repeat.py` | 反復測定: エージェントを 1 つずつ、シャッフルして、A/A コントロール付きで実行します |
| `scripts/analyze.py` | `repeat.py` の実行結果の集計 |
| `scripts/9.cleanup.sh` | デモフォルダを削除します |
| `config/opencode.json` | OpenCode の設定: ローカルモデルと、ツールなしのデモ用エージェント `ask` |

この発表の基になった測定研究(Claude Code で 210 回、OpenCode で 80 回の実行)は
https://github.com/sysnet4admin/Research/tree/main/agentic-ai/agents-md-migration にあります。
