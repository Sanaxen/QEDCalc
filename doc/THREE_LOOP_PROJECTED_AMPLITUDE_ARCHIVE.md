# 3ループ・射影済みスカラー振幅の厳密係数資料

2026年12月31日。72図に対する還元前の振幅を、マスター基底・IBP還元・還元後の係数とは別の研究成果として保存する。登録簿は [index.json](../data/three_loop_projected_amplitudes/index.json)。

## 数学的な対象

図 $G$ の元の頂点振幅から有限 $q$ の磁気射影、$d$ 次元ガンマ行列演算、オンシェル条件、スカラー積分展開を経て、登録ファミリー $F$ の座標に変換する。

$$
\mathcal A_G=K_G\widetilde{\mathcal A}_G,
\qquad
\widetilde{\mathcal A}_G=\sum_{i=1}^{T_G} A_{G,i}(d,m,z)I_F(\boldsymbol a_i).
$$

$$
I_F(\boldsymbol a_i)=\sum_{j=1}^{N_F}R_{F,ij}(d,z)M_{F,j},
\qquad
C_{G,j}=\sum_{i=1}^{T_G}A_{G,i}R_{F,ij}.
$$

本資料の対象は $\boldsymbol a_i$ と $A_{G,i}$。$R_{F,ij}$ はIBP還元の記録、$M_{F,j}$ は登録済みマスター基底、$C_{G,j}$ は別の exact master-coefficient archive の対象である。$T_G$ は図ごとの必要積分数であり、基底数 $N_F$ と異なる。$m$ を残した既存係数を保存し、質量次元の整理や $K_G$（結合定数、測度、規格化、物理的符号・対称因子を含む）の確定までは主張しない。既存のゲージ規約の係数を記録するものであり、一般のゲージパラメータ $\alpha$ の全依存性を復元するものではない。

Q01/Q41はネイティブ積分座標も保持する。

$$
\widetilde{\mathcal A}_G^{\rm native}
=\sum_i A^N_{G,i}J(\boldsymbol a_i),\qquad
J(\boldsymbol a_i)=\sum_h B_{ih} I_F(\boldsymbol a_h).
$$

$$
A_{G,h}=\sum_i A^N_{G,i}B_{ih}.
$$

歴史的ブリッジの $m^2=1$ 規約と係数に残る $m$ を区別して記録する。これは物理規格化の証明ではない。ネイティブ種指数 $\boldsymbol s$ と各項の $\boldsymbol b_i=\boldsymbol s-\boldsymbol a_i$ から分母座標の分子多項式も厳密に再構成する。これはガンマ縮約直後の未変換式を独立に再現したという意味ではない。Q08は保存したオンシェル・外部運動量置換後のスカラー積 $S_v$ による多項式を記録し、登録座標に再変換する。有限 $q$ の結果であり $z=0$ を各項に直接代入しない。

## 保存内容と判定

- 元の正式入力、トポロジー、基底ID、順序付き伝播関数、射影係数、運動学、ソースのハッシュと保存元バイト列。
- ネイティブ係数または保存済みスカラー多項式、正準積分指数、厳密有理式、座標変換、ゼロを含む集約結果。Q01/Q41は個々のブリッジ因子も記録する。
- JSONの疎多項式対を数式Markdownへ出力する。指数組別の多項式群に分割して、表示を逆読みし厳密一致を確認する。未記載の多項式項はゼロ。
- 候補は `output/three_loop_projected_amplitude_archive_candidates/<G>/<fingerprint>/` に保存する。JSON、定義・索引Markdown、100項ごとの係数Markdown、SHA256付きmanifestを生成。既存の同じ候補と内容が異なる場合は停止し、上書きしない。
- `EXACT_PROJECTED_AMPLITUDE_ARCHIVE_CANDIDATE` は候補の整合検証であり、正式登録ではない。実機ログ・候補JSON・manifestを審査し、登録版は `data/three_loop_projected_amplitudes/` と `doc/three_loop_projected_amplitudes/` へ登録する。既存のマスター係数登録は変更しない。

## 初期適用

| 図 | 既存資料 | 今回の処理 | 正式登録 |
|---|---|---|---|
| Q01 | ネイティブ910項、正準対象944本、ブリッジ2,566展開 | 保存済みネイティブ積分を読み、正準係数を再集約 | 正式登録済み |
| Q41 | 自図のネイティブ910項、正準対象944本、ブリッジ2,566展開 | 保存済みQ41射影を別個に読み、正準係数を再集約 | 正式登録済み |
| Q08 | 自図のスカラー192項・正準207積分（実機正常終了、係数207/207非ゼロ） | 保存済みスカラー多項式から厳密な座標再変換を照合 | 正式登録済み |
| その他69図 | 個別準備・調査が必要 | 各図の射影結果を共通形式へ接続 | 未登録 |

確定済み基底45ファミリー・72図・3,849本と、登録済みマスター係数Q01/Q41/Q08の132枠は変更しない。還元前の係数の正式登録は3/72図。Q01/Q41の944は正準需要数で、集約後の非ゼロ数と同一とは限らない。

## 実行

Windows実機で、Q01/Q41の保存済み成果から候補を作る（新規ガンマ行列演算・IBPなし）。

```powershell
.\run_three_loop_projected_amplitude_archive.bat 2>&1 | Tee-Object -FilePath log_three_loop_projected_amplitude_archive.txt
```

Q08の既存準備が完了した場合：

```powershell
.\run_three_loop_projected_amplitude_archive.bat --diagram Q08 2>&1 | Tee-Object -FilePath log_three_loop_projected_amplitude_archive_q08.txt
```

以後のQ08準備バッチは正常終了後に同じアーカイブ処理を呼ぶ。Python準備本体の指紋は変えない。候補生成の成功は `PROJECTED_AMPLITUDE_ARCHIVE_CANDIDATE`。標準時間上限なし、既存資源監視あり。中断時に元の準備成果を失わず再実行可能（本候補生成途中の項別チェックポイントは未実装）。将来の図は射影ソース・座標変換アダプターを追加し、同じ候補生成・数式照合・審査を適用する。


### Q08実機準備の到達点（2026-12-31）

正準射影207行と準備レポートのバイトSHA256、内部計算指紋、積分指数順、疎有理式を照合済み。元の受領JSONは [計算対象資料](../data/three_loop_coefficient_demands/Q08/canonical_projection.json) と [準備レポート](../data/three_loop_coefficient_demands/Q08/prepare_report.json) に保存（還元前アーカイブ正式登録とは別）。全207係数非ゼロ、登録基底に直接含まれる4本、残203本は還元またはゼロ規則を要する。保存スカラー多項式の独立座標再変換と数式資料生成は実機で別途実行する。従来の実機準備では新資料化バッチが未実行のため、再射影せず上記のQ08個別コマンドを実行する。

### 3図の実機候補到達（2026-12-31）

Q01/Q41は各ネイティブ910項、正準944積分（919非ゼロ・25ゼロ）、数式往復照合1,854件ずつ。Q08はスカラー192項、正準207積分すべて非ゼロ、数式往復照合399件。3件の実機manifestの構造・対象・ファイル一覧を照合し、Q08の実機ログ（4/4テストPASS）とのハッシュ一致も確認した。候補JSONの原本未受領のため、数式ファイルの再生成・全ハッシュ照合、正式登録は未実施。候補JSON 3件の受領後に登録審査を行う。正式登録0/72、実機候補3/72。新規射影・IBPは不要。

### 3図の正式登録（2026-12-31）

保存済み候補JSONとmanifestを原本照合し、51候補ファイルを全て再生成してバイトSHA256一致。Q01/Q41は元ネイティブ係数910/910と保存需要944/944に対し再集約・厳密照合、Q08は保存準備・スカラー・正準係数のハッシュおよび行一致を確認。全4,107の係数行を数式逆読み照合した。正準積分は合計2,095本（非ゼロ2,045、ゼロ50）。[正式登録インデックス](../data/three_loop_projected_amplitudes/index.json) および数式資料：[Q01](three_loop_projected_amplitudes/Q01.md)、[Q41](three_loop_projected_amplitudes/Q41.md)、[Q08](three_loop_projected_amplitudes/Q08.md)。共通審査登録プログラムは `examples/three_loop_register_projected_amplitude_archive.py`。正式JSONは元候補の指紋・manifest・バイトSHA256を保持し、元の候補を損失なく復元可能。物理共通因子の確定・ガンマ演算の独立再計算・独立IBP証明を主張しない。登録3/72図。元の候補生成プログラムと既存C係数登録は変更しない。

### Q48以降のdirect-family共通バッチ

Q48はQ08の反転・ループラベル交換により登録基底を再利用するが、係数は自図の射影から求める。`run_three_loop_direct_family_batch.bat --diagram Q48` は保存済み射影の再開、厳密座標変換、還元前資料生成、承認済みQ08 FORMでの需要閉包検証と、閉包が成立した場合の共通厳密係数合成・還元後候補資料生成まで行う。新規IBPを自動起動しない。`--prepare-only` で還元前まで。正式登録は別途実機成果の照合後に行う。Q48の実機結果は未取得。

### Q48実機到達点

自図の射影・スカラー演算約66分49秒、232スカラー項・207正準積分の候補生成成功。候補manifest SHA256 `92217b408b71efb33dc794509cc1bc5028381302ab9cef3a85b1a08ad2105677`。Q08既存FORMで全207必要積分が閉包し、還元後係数12本は正式登録済み（C登録4/72、144/5999枠）。還元前候補のJSON原本未受領、A登録は3/72のまま。新規射影・IBPの再実行不要。

### Q48射影済み振幅の正式登録

実機候補JSON・manifest原本のハッシュ照合、登録済みCアーカイブで固定された保存元3チェックポイントへの一致、および232スカラー項から207正準積分・係数の独立座標再生を確認。全439係数行の数式往復照合と8候補ファイル再生成・manifest完全一致。Q08とQ48は変換前のスカラー項数が異なるが、正準座標の207係数が全件厳密一致。公式資料：[Q48](three_loop_projected_amplitudes/Q48.md)、[JSON](../data/three_loop_projected_amplitudes/Q48.json)。還元前・還元後とも4/72正式登録。物理規格化は未照合、新規ガンマ行列演算・IBPの再実行なし。

### ファミリー単位の共通バッチ（Q02/Q45）

`run_three_loop_direct_family_batch.bat --family Q02_full` は両図の自図射影、正準変換、各A候補、必要積分和集合に対する既存FORM監査、閉包した各図のC候補生成まで連続実行する。不足する終端依存積分だけを基底アンカーとともに追加ジョブ候補へ保存。既存Kira成果は読み取り専用、ソルバーは自動起動しない。実機のA候補・C候補・必要な場合のgap reviewを照合した後、正式登録を行う。

### Q02/Q45正式登録（2026-12-31）

実機受領した独立射影のA候補JSON・manifestを検証。Q02 330スカラー項、Q45 407スカラー項、各390正準係数（全件非ゼロ・全件厳密一致）、1,517係数行の数式往復照合、21候補ファイル再生成一致。正式資料：[Q02](three_loop_projected_amplitudes/Q02.md)・[JSON](../data/three_loop_projected_amplitudes/Q02.json)、[Q45](three_loop_projected_amplitudes/Q45.md)・[JSON](../data/three_loop_projected_amplitudes/Q45.json)。A登録6/72、C登録4/72。既存還元が不足する場合でも承認済みA単独登録可能。両図共通の追加還元377本と登録31アンカーのジョブを分離し、`run_three_loop_family_gap_solve.bat --family Q02_full` で実行する（初回Kiraの中断時は状態を保全して個別再開審査、射影チェックポイントは再利用）。物理共通因子は未照合。

### Q10/Q50共通ファミリー（実機実行待ち）

Q10_fullの登録13マスター基底に対してQ10・Q50を各自の射影から正準座標へ変換する。7頂点反転と恒等ループ写像、7物理逆伝播関数への符号付き写像（重複次数2,2）を確認済み。`run_three_loop_direct_family_batch.bat --family Q10_full` が各A候補、共通需要・既存FORM閉包監査、閉包時C候補を生成する。正式登録は候補原本審査後。未閉包時のみ追加還元候補を生成し停止する。射影結果・正準係数一致は実機未確認。

### Q10/Q50射影正式登録（2027-01-01）

実機独立射影の候補原本、元チェックポイントと正準座標を厳密照合。Q10 276スカラー項、Q50 330スカラー項、各154正準係数（全件非ゼロ・全件厳密一致）。914数式往復照合・15候補ファイル再生成一致。正式資料：[Q10](three_loop_projected_amplitudes/Q10.md)・[JSON](../data/three_loop_projected_amplitudes/Q10.json)、[Q50](three_loop_projected_amplitudes/Q50.md)・[JSON](../data/three_loop_projected_amplitudes/Q50.json)。A8/72、C6/72。共通需要152本の追加還元（13基底アンカーを含むmandatory165）を `run_three_loop_family_gap_solve.bat --family Q10_full` で実行、射影は再計算しない。物理規格化未照合。
