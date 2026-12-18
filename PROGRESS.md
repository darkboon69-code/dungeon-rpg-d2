# PROGRESS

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
