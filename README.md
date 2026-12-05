# CSV Preflight JP

CSVファイルを別のシステムに取り込む前に、形式上の不整合を手元で検出するコマンドラインツールです。

日本の業務ではUTF-8のCSVだけでなく、WindowsのCP932（Windows-31J）で保存したCSVも利用されています。本ツールはそうしたファイルをアップロードせずに確認し、列数やヘッダーの不整合を入力ファイルの物理行番号付きで報告します。

## 主な機能

- UTF-8、UTF-8 BOM付き、CP932の読み込みと自動判定
- カンマ、タブ、セミコロン、パイプなどの区切り文字に対応
- 1行目を基準とした列数の検証
- 空の列名・重複した列名の検出（前後の空白を除いて比較）
- 引用符で囲まれた改行を含むフィールドにも対応し、物理行の開始・終了を表示
- 空ファイル・CSVパーサーで検出可能な構文エラーを報告

Python 3.10以上があれば、外部ライブラリは不要です。ファイルの内容を送信・変更・保存しません。

## 使い方

リポジトリを取得したディレクトリで実行します。

```bash
python csv_preflight.py data.csv
python csv_preflight.py data.csv --encoding cp932
python csv_preflight.py data.tsv --delimiter tab
python csv_preflight.py data.csv --no-header
```

インストールして使う場合：

```bash
python -m pip install .
csv-preflight-jp data.csv
```

`sample.csv` の例：

```csv
商品,数量,備考
コーヒー,2,試供品
紅茶,1
```

```text
line 3: [ROW_WIDTH] expected 3 field(s), found 2
FAILED: 3 record(s), 1 issue(s); encoding=utf-8, delimiter=','
```

### オプション

| オプション | 説明 |
|---|---|
| `--encoding auto` | 既定値。UTF-8 BOMを認識し、UTF-8で読めない場合はCP932を試す |
| `--encoding utf-8-sig` | UTF-8 BOM付きを指定（BOMなしも読み込み可能） |
| `--encoding cp932` | Windows-31Jを指定 |
| `--delimiter auto` | カンマ・タブ・セミコロン・パイプから推測。失敗時はカンマ |
| `--delimiter tab` | タブ区切りを明示 |
| `--no-header` | 最初のレコードをデータとして扱う |

終了コードは、`0` が問題なし、`1` が形式上の問題あり、`2` が読み込みエラーまたは引数エラーです。レコード数にはヘッダーも含まれます。

## 対応範囲・注意点

自動判定は文字コードの推測であり、必ずしも正しい文字コードを保証しません。判定結果が想定と違う場合は文字コードや区切り文字を明示してください。CSVの構造を検証するツールであり、金額・日付などの値や、取り込み先固有の仕様までは検証しません。ファイルはメモリに読み込むため、巨大ファイルの処理には適しません。

## テスト

```bash
python -m unittest discover -s tests -v
```

## English

CSV Preflight JP is a local command-line tool for detecting structural CSV errors before data import, with support for UTF-8 (including BOM) and CP932 files common in Japanese workflows. It checks consistent row width and missing or duplicate header names, reports physical line numbers even for multiline records, and uses only Python's standard library.

It is a newly released project intended for small, local validation workflows. Issues and pull requests are welcome.

## License

MIT.
