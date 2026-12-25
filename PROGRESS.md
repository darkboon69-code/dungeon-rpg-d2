# PROGRESS

## 2回目 不具合総点検（PR #1）— 修正なし
- 実戦闘フローで確認: d2 全10階の フロアボス/中ボス/裏ボス計30体 × 強い/弱い主人公（勝利・全滅）で、NaN・負値・戦闘フリーズなし。B5ボス撃破で `d2_f5`、B10マスター撃破で `d2_f10`＋`masterBossDefeated`/`clearedDungeonTiers[2]`、階段降下で `d2_f1/f3/f7/f9` がキューされることを確認。
- `DRPG1:` コード往復（d2 B8F・寒波Lv3・+2装備・称号・結晶）復元OK、不正コードは例外で安全に拒否。iPhone SE(320px)で鍛冶/出撃/記録タブ・封印解除モーダルの横はみ出しなし。コンソールエラー0。
- 未確認: 実機Safari、d1長時間プレイ、戦闘バランスの体感。

## 1回目 不具合総点検（PR #1）
- 修正: `optimizeMemberEquipment` の未定義関数 `getCompanionStats`→`getCompStats`（仲間の装備自動最適化でReferenceError）／`triggerDungeonEvent` の受領済みフラグを再生完了時に変更（再生途中の離脱で報酬・星鍵を失う問題）／`materials` ロード時の数値サニタイズ／鍛冶タブ選択のまま d2 未解放になった場合の表示復帰。
- 確認OK: 外部参照なし・プレースホルダー134/134・d2敵テンプレ数値・破損/未存在/null セーブでクラッシュなし・6イベント通し報酬（結晶+16・アカンパニー+4・星鍵・称号・星冠）・コンソールエラー0。

## Phase 5 完了（仕上げ・回帰点検・iPhone操作性）— 全Phase完了
- 宝箱（`openChest`）の蒼氷の結晶ドロップ（d2のみ・追加排出。木30%×1／鉄60%×1〜2／金・呪い100%×2〜3。ミミック・d1は対象外）。トースト/ログに表示。
- iPhone Safari対策: 封印解除モーダルは背景タップで閉じない（キャンセルボタンのみ。キーボード開閉の誤タップ防止）、`.uk-box` に `max-height:92dvh`＋内部スクロール＋`overscroll-behavior: contain`、鍛冶/分解/出撃/チップ等に `touch-action: manipulation`・最小タップ高40px。
- 最終単一HTML書き出し: `python3 pack_unpack.py pack -o "迷宮探索RPG_蒼氷の古代神殿_完成版.html"`

## 確認済みテスト（Phase 5）
- `verify` OK / pack後 iPhone13エミュレーションでコンソールエラー0件
- d2フィールド欠落の旧セーブ復元OK（d1既定・d2未解放・結晶0）/ d1出撃=5層・d2出撃=10層 / d2宝箱で結晶ドロップ・d1宝箱はドロップなし / 全節目イベント報酬（星鍵・称号）付与後のセーブ→ロードOK / 解除モーダル背景タップで閉じない
## 未確認（実機推奨）
- iPhone Safari 実機での入力・スクロール感、`DRPG1:` コード実読込、d1の長時間実プレイ、各節目イベントの実戦闘経由の発火、d2戦闘バランス

---

## Phase 4 完了（鍛冶強化・装備分解・節目イベント6本）
変更した関数・定数（dev.html 行番号は symbols.txt 参照）
- 節目イベント: `buildD2Scenes`＋`D2_EVENTS.push(d2_f1/f3/f5/f7/f9/f10)`（`addMaterial` 直前）。積み込み: B1/B3/B7/B9 は `doInteract` の階段処理（d2のみ `queueDungeonEvent`）、B5 は中ボス（`isD2Mid`、`mk` extras）撃破時、B10 は `beatD2Master` 内。帰還時に `playPendingDungeonEvents` が再生、records タブから回想可（Phase 2 の `#dungeonEventGrid` が `D2_EVENTS` を走査）。
- `d2_f10` grant: `crystal_seal_key` キーアイテム・称号『蒼氷の制覇者』(`state.titles`)・『蒼氷神殿の星冠』(Legendary acc, `addEquipmentOrPrompt`)・accompany×2。超裏ボスの噂は台詞で解禁（フラグ無し）。
- 鍛冶強化: `FORGE_COST` / `DISMANTLE_YIELD` / `getEquipBaseName` / `enhanceEquipment` / `getForgeEnhanceTargets`（`getEquipSellPrice` 直前）。酒場ショップに `data-stab="forge"` サブタブ（`unlockedDungeons.d2` 時のみ表示）。強化は atk/def/hp/sp(≥1)を+10%（最低+1）、`enhanceLv`(0〜5)・`baseName` を装備オブジェクトに保持、名前に `(+n)`。分解はバッグ内のみ（Rare以上・強化済みは確認モーダル、Common/Uncommon一括分解あり）。
- `getEquipSellPrice` は強化段階×20%加算。

## 次Phaseへの引き継ぎ（Phase 5）
- 回帰テスト（d1 全般・旧セーブ/`DRPG1:`コード）、iPhone Safari 操作性、コンソールエラー0確認。
- 未実装: 宝箱（`openChest`）での蒼氷の結晶ドロップ（仕様4.4②）。称号の表示UIは無し（`state.titles` に保持のみ）。`crystal_seal_key` の使い道は未定義（キーアイテム欄に表示のみ）。
- 強化済み装備は `enhanceLv/baseName` を持つ（セーブはオブジェクトごと保存。旧装備は未定義=0扱い）。

## 確認済みテスト（Phase 4）
- `verify` OK / pack後ロードでコンソールエラー0件（Playwright）
- 鍛冶強化: +1でステータス上昇・名称 `(+1)`・結晶消費、売却額加算、分解で結晶加算、D2_EVENTS 7本のシーン生成を確認
## 未確認
- 各節目イベントの実プレイ発火（実際にB1/3/7/9階段・B5中ボス・B10マスター撃破→帰還再生）、星冠のバッグ満杯時の入替UI、+5までの連続強化の見た目

---

## Phase 3 完了（d2 10階層・敵・障壁ブレイク・石碑/氷床・寒波・3Dテーマ）
変更した関数・定数（dev.html 最新行番号）
- 敵: `D2_BANDS` L4932（層帯別ステータス目安）/ `D2_ROSTER` L4941（各階の雑魚2・中ボス・フロアボス・裏ボス）→ `ENEMY_TEMPLATES.d2_*` を生成（スプライトは既存アセットを `ASSET_URLS/IMAGES` へエイリアス＋CSS `tint`。Base64追加なし）。`D2_BOSS_LISTS`、`D2_ENCOUNTER_WEIGHTS` L5014、ミミック `d2_mimic_a/b`（mimicTier 4/5流用）。B5F `d2_valkyrie_silver` / B10F `d2_absolute_zero`（`isD2Master`）/ `d2_chronos`（`isD2Final`）は `phase2: true`。
- d2 の敵HPは仕様の絶対値（`getDepthHpMult` L5649 が d2 では1、d1 のみ 1+idx×0.14。B2の×1.15補正も d1 限定）。
- 障壁ブレイク: `applyBarrierDamageMod` L10604 / `processBarrierHit` L10610。`startBattle` で `barrier/brokenTurns/phase2Triggered` 初期化、`applyElemAttackToEnemy` で弱点/クリティカル時に障壁-1、BREAKカットイン、`enemyTurn` でブレイク中の敵は行動スキップ＆解除、ターン末にフェーズ2（障壁 `max(2, barrierMax-1)` 再展開）。AoE/アイテム攻撃にも被ダメ補正（0.75/1.5倍）を適用。バッジ `#bBarrierBadge`。
- 寒波レベル: `COLD_TABLE` L10577 / `advanceColdStep` L10591（18歩Lv2・36歩Lv3）/ `resetCold`。敵ATK・獲得EXP・装備ドロップ率（+10/+20pt）・結晶ドロップ（雑魚35%+15/30pt）に反映。HUDバッジ `#uiCold`。出撃・階移動・回復の泉・石碑でリセット。
- セル9（魔力石碑）/10（極寒の氷床）: 生成は `generateRandomFloorDef` の「8b」L5917（d2のみ。石碑は各階1、氷床はB6F以降3〜5マス・金/呪い宝箱の手前優先・BFS到達性は従来検証を維持）。`useMagicStele` L10267（初回のみ3コマ会話＋恩恵：階%3で SP30%回復/宝箱開示(`fl.chestsRevealed`)/ボス弱点開示）、`applyIceFloorDamage` L9901（最大HP5%・最低1・HP1未満にならない）。ミニマップ(S/氷青)、3D/2Dスプライト(SVG)・ライト対応済み。
- 3Dテーマ: `D2_THEME_VIS` L4355（d2_ice/lib/crystal/star/abyss）、`getD2Theme` / `getStyleFloorIdx`（d2ではd1の階層別見た目分岐を無効化）/ `getIceFloorTex` / `getFloorTex`(d2はテーマ別キャッシュ)。WebGL(PS4/PS3)の壁テクスチャ・霧・環境光・粒子色・松明色と、PS2(2D)の壁/床/天井・霧に反映。BGMは仕様表どおり（`playExploreBgm`）。
- d2 マスター撃破: `dungeonProgress.d2.masterBossDefeated=true`、`clearedDungeonTiers[2]=true`、超裏ボス（全10層100%＋マスター撃破）出現判定は `checkSecretBossSpawn` 経由で動作。
- 蒼氷の結晶ドロップ（雑魚35%/中ボス・ボス2〜4/裏ボス5）を実装済み（`addMaterial`）。

## 次Phaseへの引き継ぎ（Phase 4）
- 未実装: 酒場「🔨 鍛冶強化」「装備分解」UI、節目イベント6本（`D2_EVENTS` へ d2_f1/f3/f5/f7/f9/f10 を追加し `queueDungeonEvent` で積む。フロア踏破は `doInteract` の階段処理、B5F中間ボス撃破は戦闘勝利処理、B10Fマスター撃破は `beatD2Master` 付近でキュー）、`d2_f10` の報酬（`crystal_seal_key`キーアイテム・称号『蒼氷の制覇者』・Epic/Legendaryアクセサリ『蒼氷神殿の星冠』・accompany×2・超裏ボスの噂）。
- 宝箱（`openChest`）での蒼氷の結晶ドロップは未実装（仕様4.4の「難易度2の宝箱」）。
- 現状の d2 装備名は d1 のテーブル流用（`generateEquipment` の `BASE_EQUIPS_BY_FLOOR` は level 5 で頭打ち）。必要なら後半装備名を追加。
- 2D(PS2)描画のテーマは壁/床/天井/霧のみ（粒子なし）。

## 確認済みテスト（Phase 3）
- `verify` OK / pack後JS構文OK / コンソールエラー0件（Playwright、WebGL(swiftshader)・PS4/PS3/PS2切替含む）
- d2を5回生成：全10階で石碑=1、氷床はB1〜B5で0・B6〜B10で3〜5、d1にはセル9/10なし
- 障壁：弱点で障壁-1、0枚でBREAK→被ダメ1.5倍→敵ターンスキップ→解除、HP50%以下でフェーズ2再展開（B5F）を実戦闘フローで確認
- 寒波：18/36歩でLv2/3、リセット、d1では倍率1.0。石碑（初回イベント→SP回復→探索復帰、2回目は寒波リセットのみ）、氷床ダメージ（HP1維持）を確認
- d2全10階のテーマ切替描画（エラーなし）

## 未確認（ブラウザ手動確認推奨）
- d1 の実プレイ回帰（敵HP・ボス・BGM・描画が従来どおりか）
- 実機でのPS4画質の見た目・d2 床テクスチャ色味（ヘッドレス環境では床が黄色寄りに見えるが d1 B2F も同様で既存挙動）
- d2 の戦闘バランス（仕様の目安値どおり。難易度NORMAL でHP×1.25等の既存倍率が掛かる）
- iPhone Safari 操作性（Phase 5）

---

## Phase 2 完了（酒場の2ダンジョン化・封印解除モーダル・d2_unlock）
変更した関数・定数（dev.html 最新行番号）
- 新設: `D2_EVENTS`（現状 `d2_unlock` のみ）L6086 / `addMaterial` L6118 / `queueDungeonEvent` / `triggerDungeonEvent(id, onDone)` L6129 / `playPendingDungeonEvents` L6146
- 新設: 封印解除モーダル（HTML `#unlockKeyOverlay` L3005、CSS L1852）と `openUnlockKeyModal` L6160 / `closeUnlockKeyModal` / `submitUnlockKey` L6179。判定は仕様どおり（未所持→拒否＋マスター台詞＋SE、所持かつ名称不一致→注意文、所持かつ「封鎖区の古鉄鍵」一致→`unlockedDungeons.d2=true`・`maxReachedDungeonTier>=2`・`saveGame()`・鍵は保持・`d2_unlock` 再生）。ワンタップ補完チップは `state.player.keyItems` から生成。
- 改修: `renderTavern` L13280 の `depart` タブ（d1/d2 カードを `dgCardHtml` で生成。d2 未解放時はロックカード＋「🔑 キーアイテムを入力して封印を解く」。d2 の階層ボタンは5列×2行グリッド `.ft-grid10`）。出撃ボタンは `data-depart="d1|d2"` で `state.currentDungeonId` を切替えて `departToDungeon()` を実行。階層選択もダンジョン別（d1=`state.*`、d2=`state.dungeonProgress.d2.*`）。
- 改修: `openTavern` L13010（踏破イベント後に `playPendingDungeonEvents` を再生）/ records タブに「❄ 蒼氷の古代神殿 イベント記録」(`#dungeonEventGrid`) を追加し、達成済みなら見返し可能。
- `d2_unlock` 報酬: hi_potion×2, crimson_bomb×2, `materials.ice_crystal`×3（イベント終了時に付与。再生は `claimedDungeonEvents` で1回のみ、記録タブから何度でも回想可）。

## 次Phaseへの引き継ぎ（Phase 3）
- d2 に出撃すると d2 の10層に入れるが、敵・ボス・ミミック・見た目は d1 最深層の流用（Phase 1 の仮置きのまま）。Phase 3 で差し替え。
- `D2_EVENTS` は Phase 4 の節目イベント6本（d2_f1/f3/f5/f7/f9/f10）をここへ追加し、`queueDungeonEvent(id)` で `pendingDungeonEvents` に積めば帰還時に自動再生される（`playPendingDungeonEvents` は `D2_EVENTS` に存在する id のみ再生）。
- 寒波レベル・魔力石碑(セル9)・氷床(セル10)・障壁ブレイクは未実装（state に `coldLevel/coldSteps` のみ存在）。
- 「🔨 鍛冶強化」サブタブ・装備分解は Phase 4（`state.materials.ice_crystal` と `addMaterial` は用意済み）。
- d2 を選択中に酒場へ戻っても `currentDungeonId` は 'd2' のまま。`departToDungeon` 側で出撃時に必ず再設定されるため問題なし。

## 確認済みテスト（Phase 2）
- `verify` OK / pack後JS構文OK / コンソールエラー0件（Playwright）
- 未所持＋名前一致→拒否（SE・マスター台詞）、所持＋名称不一致→注意文、チップ補完→解放→`d2_unlock` 再生→報酬付与（結晶3・hi_potion2・crimson_bomb2）→酒場へ復帰、鍵は保持
- 解放後 d2 カード（B1F〜B10F の10ボタン・5列グリッド）表示、d2 B3F スタートで出撃→`蒼氷の古代神殿 B3F` で探索開始、records タブに回想カード表示

## 未確認（ブラウザ手動確認推奨）
- iPhone Safari でのモーダル入力・誤タップ（Phase 5 で確認予定）
- 実プレイでの d1 出撃・階層選択の回帰（ロジックは `[data-ft][data-dg="d1"]` 経由に変更済み）

---

## Phase 1 完了（DUNGEON_DEFS導入・5層固定の動的化・セーブ互換）
変更した関数・定数（dev.html 最新行番号）
- 新設: `D2_FLOOR_DEFS` L4867 / `DUNGEON_DEFS` L4879 / `getActiveDungeonId` `getActiveDungeonDef` `getActiveFloorDefs` `getActiveDungeonName` L4883〜
- 新設: `getFloorTex(dungeonId, floorIdx)` L5326 / `makeDefaultD2Progress` L5341 / `getCurrentProgress` L5466
- `state` に追加: currentDungeonId, unlockedDungeons, dungeonProgress.d2, coldLevel, coldSteps, materials, claimedDungeonEvents, pendingDungeonEvents, titles
- 改修: `generateRandomFloorDef(floorIdx, dungeonId)` L5500 / `initFloors` L6616 / `buildSavePayload` L6226 / `applySaveDataToState` L6317 / `restoreFromSavePayload` L6401 / `checkSecretBossSpawn` L6805
- 改修: `PS3DungeonRenderer` キャッシュキーに dungeonId 付与（L8005, L8082）/ `draw3DLegacy` は `getFloorTex` 経由（L8951）
- 改修: `openChest`（ミミック選択を配列長で頭打ち）/ `doInteract`（上り階段は直上階、d1限定の踏破イベント積み、d2は進行状況を `getCurrentProgress`）/ `departToDungeon` / `returnToBase`（寒波リセット・動的ダンジョン名）/ `generateEquipment`（tier未指定時はダンジョンtierを反映）
- 旧セーブ（d2系フィールド欠落）は `applySaveDataToState` でデフォルト補完。d1フィールドは名称・型とも不変。

## 次Phaseへの引き継ぎ
- d2 のボス・雑魚・ミミックは仮置き（d1の最深層データを流用）。Phase 3 で `D2_FLOOR_DEFS` の secretPos・テーマ、`generateRandomFloorDef` の d2 用ボス配列、`FLOOR_ENCOUNTER_WEIGHTS` を差し替えること。
- `PS3DungeonRenderer` の壁色調・`playExploreBgm`・足音は `floorIdx` 判定のまま（d2 は d1 風の見た目）。Phase 3 で `def.theme`（d2_ice 等）で分岐させる。`getFloorTex` も d2 専用テクスチャ未対応（d1テクスチャへフォールバック）。
- 酒場 `renderTavern` の出撃UI（L13129付近、`[0,1,2,3,4]` 固定・`state.unlockedFloorIdx` 参照）は Phase 2 で2ダンジョン化する。`state.currentDungeonId` を出撃前に切り替えてから `departToDungeon()` を呼ぶ設計。
- 超裏ボス判定は `getCurrentProgress()` 経由。d2 のマスターボス撃破時は `state.dungeonProgress.d2.masterBossDefeated` を立てる処理を Phase 3 で追加（既存の L11567付近は d1 用 `state.masterBossDefeated`）。
- `state.defeatedBosses` は出撃ごとの実行時状態のためそのまま使用（`dungeonProgress.d2.defeatedBosses` は予約フィールド）。
- 難易度1の踏破イベントキュー（`queueFloorClearEvent`）は d1 限定にガード済み。d2 は Phase 4 で `pendingDungeonEvents` を使用。

## 確認済みテスト
- `pack_unpack.py verify` OK（プレースホルダー134/134、タグ一致）
- `pack` 後の単一HTML: JS構文チェックOK、Playwrightでロード時コンソールエラー0件
- ヘッドレス検証: d1=5層/d2=10層生成、d2最終層のみ脱出装置(7)・他は下り階段(3)、d2 B8F探索中セーブ→ロードで dungeonId・階層・寒波Lv復元、d2フィールド欠落の旧セーブ形式の読込OK

## 未確認（ブラウザ手動確認推奨）
- d1 の実プレイ（探索・戦闘・階段・超裏ボス）の目視確認
- 実ブラウザでの旧 localStorage セーブ / `DRPG1:` コード読込
