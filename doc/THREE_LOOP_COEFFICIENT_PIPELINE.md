# 3ループ厳密係数の統合実行入口

## 使用方法

Windows PowerShell（QEDCalcのリポジトリルート、既存の .venv と WSL/Kira環境を使用）:

```powershell
.\run_three_loop_exact_coefficients.bat --plan-only
.\run_three_loop_exact_coefficients.bat --diagram Q10
.\run_three_loop_exact_coefficients.bat --family Q10_full
.\run_three_loop_exact_coefficients.bat --all-ready
```

- `--plan-only` は72図の登録・実行可否を読み取り専用で表示する。個別図またはファミリーとの併用も可能。射影、追加還元、候補生成を起動しない。
- `--diagram` は指定した1図の係数合成だけを対象とする。承認済み共通還元の実行が必要なら、そのファミリー累積需要分のKiraを実行するが、他図の係数合成は起動しない。
- `--family` は同一の登録ファミリーの図をまとめて処理する。対応済みdirect-familyは一回だけ起動。登録済み図はスキップする。
- `--all-ready` は準備を開始できる実装済みの図も対象（射影は長時間となり得る）。グループ単位で逐次処理し、重い計算の並列起動はしない。未対応、登録済み、未承認gapはスキップ。新規gapで終了コード2の場合は別の対応済みグループに進む。その他の異常終了は後続起動を停止する。
- 未承認gapを再検査したい場合に限り、個別図/ファミリーに `--refresh-review` を付ける。既存FORMの再検査であり、承認がなければKiraは起動しない。
- 従来どおり `--regression`（明示再検証）、`--archive-report PATH --report-sha256 SHA` を利用できる。任意の `--hours 2/12/24` は対応する既存ガードに渡す。既定の時間上限なし。承認済み全ファミリーgapの時間指定はKiraに適用され、成功後の合成は既存gapバッチ仕様どおり時間上限なし。

## 計画ステータス

| 状態 | 意味 |
|---|---|
| ALREADY_REGISTERED | 厳密マスター係数登録済み。通常は実行しない |
| READY_TO_PREPARE | 自図の射影準備が可能。厳密係数合成が可能であることはまだ確認していない |
| READY_TO_RESUME_PROJECTION | 保存スカラーチェックポイントから後続処理を再開可能 |
| READY_TO_REVIEW_REDUCTIONS | 現在の正準射影のチェックポイントが揃い、還元の再利用/不足検査を実行可能 |
| READY_APPROVED_FAMILY_GAP | 承認済み追加還元の入力照合が成立 |
| READY_AUDIT_SOLVED_GAP | 正常終了証跡あり。保存還元の閉包監査が必要 |
| READY_PREFLIGHT_ONLY / READY_REGRESSION_PREFLIGHT_ONLY | 従来の係数アダプターの実行前検査を通過 |
| BLOCKED_GAP_REVIEW_REQUIRED | 過去のgapレビューに同一図スコープ・需要件数・未解決集合の整合がある。承認待ちの目安であり、還元証明ではない |
| BLOCKED_APPROVED_GAP_PREFLIGHT | 承認内容と実機データの照合失敗、または中断状態。既存計算を保全 |
| BLOCKED_PROJECTION_REVIEW / BLOCKED_FAMILY_MEMBER | 射影指紋/成果との不整合、またはファミリー内の未解決状態 |
| BLOCKED_DIAGRAM_ADAPTER_NOT_IMPLEMENTED | 対象図の実装が未接続 |
| その他 BLOCKED_* | 従来アダプターの入力/レビュー不足 |

`COEFFICIENT_PIPELINE_PLAN` に全体の件数、係数枠、図別の経路・状態を出力する。`synthesis_ready` は従来アダプターの事前検査通過のみ表す。direct/gap側は実際の閉包検証後に合成へ進む。`COEFFICIENT_PIPELINE_RESULT` に各実行結果を出す。終了0は全72図の計算完了を意味しない。明示指定で保留が残る場合または実行後に新規gapが発見された場合は2。all-readyで未対応/既存保留のみの場合は0で終了し計画に残す。

## 構成と安全方針

`examples/three_loop_coefficient_pipeline.py` が入口。内部で既存の以下を順次呼び出す。

- `three_loop_exact_coefficients.py`：既存準備済みアダプターと共通係数API・候補資料生成。
- `three_loop_direct_family_batch.py`：自図射影・正準変換・A資料生成・共通還元照合・C候補生成。
- `three_loop_family_gap_solve.py`：承認済み共通gapのKira・閉包監査・保存射影からの再開。

三者は変更せず、低レベルの既存バッチも残す。統合入口にはnative kill-onlyガードを重ねない。各native演算は個別ガード、Kiraは専用Windows/WSL監視で実行する。未承認Kiraの実行、登録済み図の暗黙の再計算、未完了Kira状態の自動削除・自動再開は行わない。新規gap承認時にはA候補原本とレビューを審査し、登録済み基底に対する閉包の実機監査を行う。候補の正式登録は引き続き明示審査による。

2027-01-01時点の対応範囲：登録済み8図（C232/5999）以外の64図はアダプター未接続。統合入口の計画・分岐・既存登録スキップはローカル確認済み、実機統合入口は未確認。次の新規ファミリーの接続時に実際の重計算経路を確認する。

## 実機計画検証（2027-01-01）

Windows実機の `--plan-only` ログを受領し、44/44テスト合格（4.445秒）、最終計画72図・5,999枠、登録済み8図（232枠）・アダプター未接続64図を照合した。実機の読み取り専用入口は検証済み。実際の新規重計算経路は未検証。ログ中のテスト用終了コード1/2は意図した分岐である。

## 2027-01-02 対応範囲拡張（未処理6ファミリー）

| ファミリー | 図 | 各図の登録基底 | 初期gapシード |
|---|---|---:|---|
| Q05_full | Q05, Q42 | 31 | r9s3d3 |
| Q09_full | Q09, Q49 | 32 | r9s3d2 |
| Q12_full | Q12, Q35 | 63 | r9s3d2 |
| Q17_full | Q17, Q37 | 61 | r9s3d2 |
| Q18_full | Q18, Q38 | 36 | r9s3d1 |
| Q20_full | Q20, Q40 | 38 | r9s3d1 |

追加12図・522枠は READY_TO_PREPARE（係数合成準備開始可能。還元閉包未確認）。A/C登録済み12図・352 C枠、未接続48図。既設 --all-ready で6ファミリーを逐次処理でき、初回は --family Q05_full を推奨。登録設定のSHA照合と全伝播関数の正準写像照合を通過済み。実需要と登録アンカーでgapシードを拡大する。未承認Kiraは起動しない。射影資料昇格時は共通source replayと個別候補の明示承認が必要。実機重計算未実施。58/58ローカルテスト合格。
