# 迷宮探索RPG 拡張設計書：新ダンジョン『蒼氷の古代神殿（難易度2・全10階層）』実装仕様

本書は、単一HTMLブラウザゲーム『迷宮探索RPG - 酒場拠点＆古びた地下道 3Dダンジョン.html』に対して、Claude Code が非破壊で拡張実装を行うための**企画・計画・詳細設計書**である。

---

## 1. 絶対条件・制約事項

1. **非破壊・互換性厳守**
   - 既存の HTML / CSS / JS、UIレイアウト、セーブ／ロード互換性（`SAVE_KEY = 'dungeon_rpg_tavern_v2'`、`SAVE_SLOTS_KEY = 'dungeon_rpg_save_slots_v1'`、引き継ぎコード `DRPG1:`）、および埋め込み音声データ（`BGM_AUDIO_URLS` 等の Base64 データ）は極力維持し、破壊的変更を行わないこと。
   - 既存の難易度1ダンジョン「古びた地下道」（B1F〜B5F探索・戦闘・ボス・超裏ボス・踏破イベント・音声・3D描画）の挙動を一切壊さないこと。
2. **単一HTML完結**
   - 外部ファイル分割・外部ライブラリ追加・ビルド工程は一切行わず、ブラウザ単体で動作する1つの完結した単一HTMLファイルとして出力すること。
   - Base64データの肥大化を防ぐため、新敵・新ギミックの画像は既存 `ASSET_URLS` の流用＋CSS色調フィルタ（`hue-rotate` / `brightness` / `saturate`）または軽量インラインSVG（`makeSvgDataUrl`）で実装すること。
3. **事前確認の徹底**
   - 実装着手前に、対象HTML内の以下の既存シンボルを必ず読み込んで構造を確認すること。
     - `FLOOR_DEFS`, `FLOOR_TEX`, `ENEMY_TEMPLATES`, `FLOOR_ENCOUNTER_WEIGHTS`, `BASE_EQUIPS_BY_FLOOR`
     - `state`, `generateRandomFloorDef`, `initFloors`, `checkSecretBossSpawn`, `openChest`, `doInteract`
     - `PS3DungeonRenderer`, `draw3DLegacy`, `buildFloorTextures`
     - `renderTavern`, `departToDungeon`, `returnToBase`, `getDungeonGachaProgress`, `generateEquipment`
     - `startCustomEvent`, `FLOOR_CLEAR_EVENTS`, `buildSavePayload`, `applySaveDataToState`, `restoreFromSavePayload`
4. **納品・報告要件**
   - リポジトリ運用中の場合は対象HTMLを更新してコミット＆プッシュし、ダウンロード可能なパスを案内すること。チャット／ローカル出力の場合は省略（`// ... 中略`）なしで全文を出力すること。
   - 完了後、**変更箇所一覧**と**既存セーブデータ互換性への影響**を箇条書きで報告すること。

---

## 2. 企画仕様：新ダンジョン『蒼氷の古代神殿（ダンジョン難易度：2）』

### 2.1 基本仕様
- **ダンジョンID**：`d2`（既存「古びた地下道」を `d1` とする）
- **表示名**：`蒼氷の古代神殿（ダンジョン難易度：2）`
- **階層数**：全 **10階層（B1F〜B10F）**
- **解放条件**：難易度1のB5Fマスターボス `chaos_behemoth` 撃破報酬として既存実装済みのキーアイテム `iron_key_sealed`（『封鎖区の古鉄鍵』）を、酒場の封印解除UIで入力して解放。
- **装備ドロップTier**：難易度2探索中は `generateEquipment` に `dungeonTierOverride: 2`（`ilv +10`）を適用。
- **制覇報酬**：B10Fマスターボス撃破で `state.clearedDungeonTiers[2] = true`、次回拡張用キーアイテム `id: 'crystal_seal_key'`（『永劫氷域の星鍵』）、および称号 `蒼氷の制覇者` を付与。

### 2.2 全10階層の構成・3D演出・ボス・イベント一覧

| 階層 | サブタイトル | 3Dテーマ（色調・霧・粒子） | 割当BGM（既存流用） | フロアボス / 中ボス / 裏ボス（100%出現） | 節目イベント |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **B1F** | B1F 氷結の玄関回廊 | 氷青石壁・淡い冷気霧・雪片 | `dungeon_b2` | フロストガーディアン / 氷牙ウルフ / 氷結の魔導卿 | B1F踏破イベント（鍛冶強化案内） |
| **B2F** | B2F 凍結書庫 | 蒼銀石壁・青白い発光紋 | `dungeon_b1` | アイスゴーレム / 凍てつく司書 / 蒼銀の魔龍 | 石碑ミニイベント |
| **B3F** | B3F 氷柱の回廊 | 深青氷壁・濃霧 | `dungeon_b2` | ブリザードワイバーン / 氷槍の騎士 / 吹雪の妖精王 | B3F踏破イベント（障壁ブレイク指南） |
| **B4F** | B4F 結晶回廊 | 紫蒼クリスタル壁・強ブルーム | `dungeon_b34` | クリスタルマンティス / 晶鎧の重騎士 / 晶域の女王 | 石碑ミニイベント |
| **B5F** | B5F 凍れる大聖堂 | 白金×氷青壁（中間関門） | `dungeon_b34` | **中間大ボス**：白銀の聖騎士ヴァルキリー / 聖堂の番人 / 堕天の聖女 | **B5F中間踏破イベント**（後半解禁） |
| **B6F** | B6F 極寒の裂け目 | 濃紺×氷裂壁（極寒氷床登場） | `dungeon_b34` | フロストジャイアント / 氷獄の処刑人 / 氷河の巨獣 | 氷床ギミック警告ミニイベント |
| **B7F** | B7F 星辰の観測塔 | 金×濃紺古代壁・星屑粒子 | `dungeon_b34` | アストラルメイジ / 星鎧のデュラハン / 星喰いの魔眼 | B7F踏破イベント（神殿の真実） |
| **B8F** | B8F 蒼炎の祭壇 | 青白い炎脈壁・蒼炎粒子 | `dungeon_b5` | 蒼炎のイフリート / 蒼炎の魔将 / 蒼炎龍バハムート | 石碑ミニイベント |
| **B9F** | B9F 永劫の回廊 | 漆黒×氷青の混沌壁 | `dungeon_b5` | タイムキーパー / 虚氷の審判者 / 終焉の死神卿 | **B9F決戦前夜イベント** |
| **B10F** | B10F 永劫の玉座 | 漆黒×氷青＋激しい吹雪 | `dungeon_b5` | **マスターボス**：氷帝アブソリュートゼロ<br>**超裏ボス**：星界の古龍クロノス | **B10F制覇イベント**（星鍵＆称号） |

### 2.3 難易度・ステータス設計目安
難易度1 B5F（雑魚 HP 215〜260 / ATK 42〜47、`chaos_behemoth` HP 780 / ATK 60 / DEF 26）のクリア直後から段階的に手応えが増す曲線とする。

| 層帯 | 雑魚敵 HP | 雑魚敵 ATK / DEF | 中ボス HP / ATK | フロアボス HP / ATK / DEF | 障壁枚数（ボス） |
| :--- | :---: | :---: | :---: | :---: | :---: |
| B1F〜B2F | 320〜390 | 52〜58 / 24〜28 | 680〜760 / 64 | 920〜1050 / 68 / 30 | 2枚 |
| B3F〜B4F | 410〜480 | 60〜66 / 28〜31 | 820〜920 / 70 | 1120〜1250 / 74 / 32 | 2枚 |
| B5F（中間） | 500〜540 | 68〜72 / 32 | 1020 / 75 | 1420 / 78 / 34 | 3枚 |
| B6F〜B8F | 560〜680 | 74〜82 / 33〜36 | 1150〜1350 / 82 | 1500〜1680 / 84 / 36 | 3枚 |
| B9F | 700〜750 | 84〜86 / 37 | 1450 / 86 | 1720 / 86 / 37 | 3枚 |
| B10F（最深） | 760〜820 | 86〜90 / 38 | 1550 / 90 | **マスターボス**：1850 / 88 / 38<br>**超裏ボス**：2900 / 105 / 44 | マスター：4枚<br>超裏ボス：4枚 |

---

## 3. キーアイテム入力による解放システム仕様

### 3.1 UI配置（酒場 `depart` タブ）
- `renderTavern()` の `state.tavernTab === 'depart'` 内に、既存の「古びた地下道（難易度：1）」カードの下へ「蒼氷の古代神殿（難易度：2）」カードを追加する。
- **未解放時（`!state.unlockedDungeons.d2`）**：
  - ロック状態のカードを表示し、ボタン **「🔑 キーアイテムを入力して封印を解く」** を配置。
- **解放済み（`state.unlockedDungeons.d2 === true`）**：
  - 難易度1（B1F〜B5F）と難易度2（B1F〜B10F：5列×2行の折り返しグリッド）の両カードで、それぞれ個別の到達階層と出撃ボタンを表示。出撃ボタン押下時に `state.currentDungeonId` を対象ダンジョン（`'d1'` or `'d2'`）へ切り替えて `departToDungeon()` を実行する。

### 3.2 封印解除モーダル仕様
- **構成要素**：
  1. 説明テキスト：「難易度1の最深部で手に入れたキーアイテムの名前を入力するか、所持キーアイテムから選択して封印を解いてください。」
  2. テキスト入力欄：`<input id="unlockKeyInput" type="text" placeholder="キーアイテム名を入力..." />`
  3. ワンタップ補完リスト：現在 `state.player.keyItems` に所持しているアイテムをチップボタンとして表示し、タップすると入力欄へアイテム名を自動入力（スマホでの入力負荷軽減）。
  4. 実行ボタン：「封印を解く」／ 閉じるボタン：「キャンセル」
- **解放判定ロジック**：
  1. 入力値を `trim()` して正規化。
  2. `state.player.keyItems` に `id === 'iron_key_sealed'` が存在するか確認。
  3. **所持あり かつ 入力値 === `'封鎖区の古鉄鍵'`**：
     - 解放成功：`state.unlockedDungeons.d2 = true`、`state.maxReachedDungeonTier = Math.max(state.maxReachedDungeonTier || 1, 2)`、`saveGame()`。
     - キーアイテムは消費せず記念として保持する。
     - モーダルを閉じ、即座に解放イベントシナリオ `d2_unlock` を `startCustomEvent` で再生する。
  4. **未所持（名前だけ一致含む）**：
     - エラーSE（`sound.seResist()`）＋マスターの拒否メッセージ（例：「名前だけ知ってても扉は開かねえぞ！古びた地下道B5Fのマスターボスから『封鎖区の古鉄鍵』の現物を奪ってこい！」）。
  5. **所持ありだが名称不一致**：
     - 「その名前では封印が反応しないようだ……所持しているキーアイテム名を確認しよう。」と表示。

---

## 4. 新ダンジョンからの新要素（4種）詳細設計

### 4.1 戦闘新要素：氷結障壁（ブレイクシステム）
- **対象**：難易度2の中ボス・フロアボス・マスターボス・超裏ボス（`ENEMY_TEMPLATES` に `barrierMax: 2 | 3 | 4` を定義）。
- **戦闘状態プロパティ**：`battleEnemy.barrier = tpl.barrierMax || 0`、`battleEnemy.brokenTurns = 0`、`battleEnemy.phase2Triggered = false`。
- **挙動**：
  - `barrier > 0` の間、敵への被ダメージを **0.75倍** に軽減。敵HPバー付近に `🛡障壁 ×N` バッジを表示。
  - プレイヤー／仲間の攻撃が **WEAK（弱点）** または **CRITICAL** だった場合、`barrier` を1減少。
  - `barrier` が `0` になった瞬間、**「BREAK!! 氷結障壁を粉砕！」** のカットイン＆演出を発動し、`brokenTurns = 1` を付与。
  - `brokenTurns > 0` の間、敵への被ダメージが **1.5倍** になり、次の敵ターンはその敵の行動が1ターン完全スキップされ、ターン終了時に `brokenTurns = 0` に戻る。
  - B5F中間大ボス・B10Fマスターボス・超裏ボスは、HPが50%以下になった最初のターン終了時に `phase2Triggered = true` となり、セリフカットインとともに `barrier` を再展開（`Math.max(2, tpl.barrierMax - 1)` 枚）する。

### 4.2 探索新要素：新マップセル（魔力石碑・極寒の氷床）
既存のセル定義（`0:通路, 1:壁, 2:木扉, 3:下り階段, 4:上り階段, 5:回復の泉, 6:重鉄扉, 7:脱出装置, 8:帰還陣`）に対し、難易度2専用の新セルを2種追加する。

| セル値 | 名称 | 配置条件 | 挙動・演出 |
| :---: | :--- | :--- | :--- |
| **`9`** | 古代の魔力石碑 | 難易度2の各階に1か所（行き止まりまたは通路脇） | 正面で調べる／踏んでインタラクトすると、初回のみ2〜3コマの短い会話イベントが発生し、以下3種のうち階層に応じた恩恵を1つ発動＋寒波レベルをLv.1にリセット：<br>① 生存パーティ全員のSP30%回復<br>② 現フロアの全宝箱位置をミニマップに開示<br>③ 現フロアボスの弱点属性を1つ `knownAffinities` へ開示 |
| **`10`** | 極寒の氷床 | 難易度2のB6F〜B10Fに3〜5マス配置（金宝箱・呪い宝箱の手前など） | 踏んだ瞬間に冷気フラッシュ＆SEが鳴り、生存パーティ全員が最大HPの5%ダメージ（最低1、HP1未満にはならない）を受ける。ミニマップ上では氷青色で明示する。 |

### 4.3 探索新要素：寒波レベル（環境変動システム）
- **対象**：`state.currentDungeonId === 'd2'` の探索中のみ有効（`d1` では非表示・無効）。
- **変動ロジック**：
  - 出撃時およびフロア移動直後は `state.coldLevel = 1`, `state.coldSteps = 0`。
  - 歩数カウント `state.coldSteps` が18歩で **Lv.2（吹雪）**、36歩で **Lv.3（極寒）** へ上昇（ログ通知あり）。
  - 「魔力石碑（セル9）」の起動、または「回復の泉（セル5）」の利用で `coldLevel = 1`, `coldSteps = 0` にリセット。
- **効果テーブル**：

| 寒波レベル | HUD表示バッジ | 敵ATK補正 | 獲得EXP補正 | レア装備ドロップ率・結晶ドロップ補正 |
| :---: | :--- | :---: | :---: | :--- |
| **Lv.1** | `❄ 静寂` | ×1.00 | ×1.00 | 標準 |
| **Lv.2** | `🌨 吹雪` | ×1.06 | ×1.12 | 装備ドロップ率 +10% / 結晶ドロップ率 +15% |
| **Lv.3** | `🧊 極寒` | ×1.12 | ×1.25 | 装備ドロップ率 +20% / 結晶ドロップ率 +30% |

### 4.4 拠点新要素：酒場「鍛冶強化（+1〜+5）」＆「装備分解」
- **解放タイミング**：`state.unlockedDungeons.d2 === true` になった時点で、酒場「ショップ」タブ内のサブタブ（購入／売却）に **「🔨 鍛冶強化」** を追加表示。
- **新素材**：`state.materials.ice_crystal`（表示名：**『蒼氷の結晶』**）。
  - 入手手段：① 難易度2の敵撃破時（雑魚35%で1個、中ボス・ボス確定2〜4個、裏ボス確定5個）、② 難易度2の宝箱、③ 鍛冶強化タブ内の「不要装備を分解して結晶化」（Common:1 / Uncommon:1 / Rare:2 / Epic:3 / Legendary:5個）。
- **強化仕様**：
  - 対象：主人公・パーティ・バッグ内の武器／防具／装飾品（`slot !== 'bag'`）。
  - 上限：`enhanceLv` は `0`〜`5`（旧装備は未定義＝`0` 扱い）。
  - 強化効果：1段階ごとに現在ステータス（`atk`, `def`, `hp`, `sp` のうち値が1以上の項目）を約 **+10%**（最低+1）上昇させ、UI表示名に `(+1)`〜`(+5)` を付与。売却価格 `getEquipSellPrice` も強化段階に応じて加算。
  - コスト目安：`+1`（結晶1・150G）／`+2`（結晶2・300G）／`+3`（結晶3・500G）／`+4`（結晶5・800G）／`+5`（結晶8・1200G）。

---

## 5. イベントシナリオ仕様（`startCustomEvent` 活用）

既存の酒場掛け合いスタイル（マスター・常連客・主人公）を踏襲し、以下を実装する。すべて酒場「記録（`records`）」タブで回想再生可能にする。

1. **解放イベント `d2_unlock`：「古鉄鍵が導く蒼氷の門」**
   - 発生：キーアイテム入力による解放成功時に即再生。
   - 内容：酒場地下の封印扉に『封鎖区の古鉄鍵』を差し込む演出、冷気の噴出、マスターによる神殿と鍛冶強化の説明。
   - 報酬：`hi_potion ×2`, `crimson_bomb ×2`, `ice_crystal ×3`。
2. **節目踏破イベント（全6本：達成時に `pendingDungeonEvents` へ積まれ、拠点帰還時に自動再生）**
   - `d2_f1`（B1F踏破）：「氷結の洗礼と蒼氷の結晶」→ 報酬：`ice_crystal ×3`, `energy_sake ×2`
   - `d2_f3`（B3F踏破）：「障壁を砕く一撃」→ 報酬：`thunder_seal ×2`, `crimson_bomb ×2`
   - `d2_f5`（B5F中間大ボス撃破）：「凍れる大聖堂を越えて」→ 報酬：`return_stone ×2`, `elixir_miracle ×2`, `ice_crystal ×5`
   - `d2_f7`（B7F踏破）：「星辰の観測塔に遺された記録」→ 報酬：`accompany ×1`, `elixir_miracle ×2`
   - `d2_f9`（B9F踏破）：「永劫の玉座・決戦前夜」→ 報酬：`accompany ×1`, `elixir_miracle ×3`, `ice_crystal ×8`
   - `d2_f10`（B10Fマスターボス撃破）：「蒼氷の制覇者、新たな星鍵を手に」→ 報酬：重要キーアイテム『永劫氷域の星鍵（`crystal_seal_key`）』、称号『蒼氷の制覇者』、専用Epic/Legendaryアクセサリ『蒼氷神殿の星冠』、`accompany ×2`。さらに全10層100%踏破で出現する超裏ボス『星界の古龍クロノス』の噂を解禁。

---

## 6. 既存コード改修マップ（5層固定ハードコードの解消一覧）

現行HTMLのコード解析により、以下の箇所が「5層固定」または「ダンジョン1直書き」となっている。10階層化に伴うエラーを防ぐため、すべて動的化すること。

| 対象関数・箇所（現行行目安） | 現行の問題点（5層固定・直書き） | 改修内容 |
| :--- | :--- | :--- |
| `FLOOR_DEFS` (L4858) | 5要素の単一配列 | `DUNGEON_DEFS = { d1: { name: '古びた地下道', tier: 1, floors: FLOOR_DEFS }, d2: { name: '蒼氷の古代神殿', tier: 2, floors: D2_FLOOR_DEFS } }` を新設し、`getActiveDungeonDef()` / `getActiveFloorDefs()` 経由で参照 |
| `initFloors` (L6532) | `FLOOR_DEFS.map(...)` | `getActiveFloorDefs().map(...)` に変更し、`d1` は5層、`d2` は10層を生成 |
| `generateRandomFloorDef` (L5456) | `FLOOR_DEFS[floorIdx]` および5要素ボス配列固定 | `dungeonId` を受け取り、`d1` / `d2` ごとのフロア定義・雑魚プール・中ボス・フロアボス・裏ボス配列を参照。`d2` ではセル9（石碑）およびB6F以降にセル10（氷床）を安全配置（スタート〜階段の到達可能性BFSチェックを維持） |
| `buildSavePayload` (L6179) | `state.floors.length === 5` | `state.floors.length > 0` に変更し、`dungeonState` に `dungeonId`, `coldLevel`, `coldSteps` を保存 |
| `restoreFromSavePayload` (L6324, 6327) | `floors.length === 5` / `Math.min(4, ds.floorIdx)` / ログに `'古びた地下道'` 直書き | `floors.length > 0`、上限 `ds.floors.length - 1`、`dungeonId = ds.dungeonId || 'd1'` で復元。ログ表示も動的ダンジョン名へ変更 |
| `applySaveDataToState` (L6282, 6286) | `d1` フィールドのみ復元 | `d1` は完全維持したまま、`currentDungeonId`, `unlockedDungeons`, `dungeonProgress`, `coldLevel`, `coldSteps`, `materials`, `claimedDungeonEvents`, `pendingDungeonEvents`, `titles` をデフォルト値付きで安全に復元 |
| `checkSecretBossSpawn` (L6718, 6725) | `flIdx < 5` / `flIdx === 4` / `state.floor100Cleared` 固定 | `getCurrentProgress()` ヘルパー経由で現在ダンジョンの `floor100Cleared`（長さ5または10）と `masterBossDefeated` を参照し、最終層判定を `flIdx === floorCount - 1` に変更 |
| `PS3DungeonRenderer` (L7593, 7608, 7662, 7922) | `floorIdx === 4` 判定・キャッシュキー `${floorIdx}_${gfxQuality}` | キャッシュキーを `${dungeonId}_${floorIdx}_${gfxQuality}` に変更し、フロアの `theme` 文字列（`'d2_ice'`, `'d2_lib'`, `'d2_crystal'`, `'d2_star'`, `'d2_abyss'` 等）で壁色調・霧・発光・パーティクルを切替 |
| `draw3DLegacy` (L8859) | `FLOOR_TEX[state.floorIdx]` | `getFloorTex(state.currentDungeonId, state.floorIdx)` ヘルパー化し、B6F〜B10Fでも `undefined` にならないよう `d2` 用テクスチャを返却 |
| `openChest` (L9660) | `mimicByFloor`（長さ5）＋ `Math.min(4, floorIdx)` | ダンジョン別ミミック選択に変更し、`d2` では階層に応じた高難度ミミックと `dungeonTierOverride: 2` 装備＋結晶ドロップを処理 |
| `generateEquipment` (L6633, 6656) | `tierBonus` が未指定時0 / `Math.min(4, floorLv - 1)` | 未指定時は現在ダンジョンの `tier` を反映。`d2` 用の後半装備名テーブルを追加または安全にマッピング |
| `renderTavern` (L13073) | `[0,1,2,3,4].map(...)` | ダンジョンごとの階層数からボタンを動的生成（10層はスマホでも押しやすい5列×2行グリッド） |
| `doInteract` / `departToDungeon` / `returnToBase` | `'古びた地下道'` / `'石造りの地下迷宮'` 直書き、上り階段が `floorIdx = 0` 固定 | 動的ダンジョン名・サブタイトル参照へ修正。上り階段は `Math.max(0, state.floorIdx - 1)` または直上階へ戻れるよう整合性を取る |

---

## 7. セーブ／ロード後方互換スキーマ

既存の `d1` フィールドは名称・型を一切変更せず保持し、以下を追加する。旧セーブ読み込み時にこれらが欠落していてもエラーを出さずに初期値で補完する。

```javascript
// 追加フィールドのデフォルト値（applySaveDataToState で補完）
state.currentDungeonId = d.currentDungeonId === 'd2' ? 'd2' : 'd1';
state.unlockedDungeons = Object.assign({ d1: true, d2: false }, d.unlockedDungeons || {});
const d2Raw = (d.dungeonProgress && d.dungeonProgress.d2) ? d.dungeonProgress.d2 : {};
state.dungeonProgress = {
  d2: {
    unlockedFloorIdx: Math.max(0, Math.min(9, Number(d2Raw.unlockedFloorIdx) || 0)),
    selectedStartFloor: Math.max(0, Math.min(9, Number(d2Raw.selectedStartFloor) || 0)),
    masterBossDefeated: !!d2Raw.masterBossDefeated,
    floor100Cleared: Array.isArray(d2Raw.floor100Cleared) && d2Raw.floor100Cleared.length === 10
      ? d2Raw.floor100Cleared.map(Boolean)
      : Array(10).fill(false),
    defeatedBosses: (d2Raw.defeatedBosses && typeof d2Raw.defeatedBosses === 'object')
      ? JSON.parse(JSON.stringify(d2Raw.defeatedBosses))
      : {}
  }
};
state.coldLevel = Math.max(1, Math.min(3, Number(d.coldLevel) || 1));
state.coldSteps = Math.max(0, Number(d.coldSteps) || 0);
state.materials = Object.assign({ ice_crystal: 0 }, d.materials || {});
state.claimedDungeonEvents = (d.claimedDungeonEvents && typeof d.claimedDungeonEvents === 'object')
  ? JSON.parse(JSON.stringify(d.claimedDungeonEvents))
  : {};
state.pendingDungeonEvents = Array.isArray(d.pendingDungeonEvents)
  ? d.pendingDungeonEvents.filter((id) => typeof id === 'string' && !state.claimedDungeonEvents[id])
  : [];
state.titles = Array.isArray(d.titles) ? d.titles.slice() : [];
```

---

## 8. 実装フェーズ計画＆受け入れテスト（QA）チェックリスト

### 実装順序
1. **Phase 1**：`DUNGEON_DEFS` 導入、5層固定ハードコードの動的化、セーブ／ロード後方互換実装。
2. **Phase 2**：酒場 `depart` タブの2ダンジョン化、キーアイテム入力解放モーダル、解放イベント `d2_unlock` 実装。
3. **Phase 3**：`d2` 10階層定義、敵テンプレート、3D描画（WebGL2 / 2D両方）テーマ追加、障壁ブレイク・魔力石碑・極寒氷床・寒波レベル実装。
4. **Phase 4**：酒場「🔨 鍛冶強化」＆「装備分解」UI、節目踏破イベント6本、記録タブ回想カード実装。
5. **Phase 5**：回帰テスト、iPhone Safari 操作性確認（モーダル誤タップ・スクロール干渉対策）、コンソールエラーゼロ確認。

### 受け入れテストチェックリスト
- [ ] 旧セーブデータ（`d2` フィールド未所持）を `localStorage` および `DRPG1:` コードからロードしてエラーなく再開できる。
- [ ] 難易度1（B1F〜B5F）の探索・戦闘・階段・セーブ＆ロード・超裏ボス・踏破イベントが従来通り動作する。
- [ ] `iron_key_sealed` 未所持状態で「封鎖区の古鉄鍵」を入力すると拒否され、所持状態で入力（またはワンタップ補完）すると解放イベントが再生され `d2` が解放される。
- [ ] 難易度2の B1F〜B10F すべてで3D描画（PS4/PS3/PS2画質切替含む）・ミニマップ・戦闘・宝箱・魔力石碑（セル9）・極寒氷床（セル10・B6F以降）・寒波レベルがエラーなく動作する。
- [ ] 難易度2の B6F〜B10F で探索中セーブ→ロードを行い、同じダンジョン・同じ階層・同じ座標・寒波レベルで正常復帰できる。
- [ ] ボスの氷結障壁が弱点／クリティカルで削れ、0枚で BREAK!!（1ターン行動不能＋1.5倍ダメージ）が発動する。
- [ ] 酒場「鍛冶強化」で装備を `+1`〜`+5` に強化でき、ステータス上昇・名称表示・セーブ保持・装備分解による結晶獲得が正常に機能する。
- [ ] B10Fマスターボス撃破で『永劫氷域の星鍵』と称号が付与され、全10層100%踏破＋撃破後に超裏ボス『星界の古龍クロノス』が出現する。
- [ ] コンソールエラー・未定義参照エラーが一切発生しない。
