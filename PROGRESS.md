# PROGRESS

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
