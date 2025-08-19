# Step 1 — 프로젝트 셋업 & 루프 골격

## 1. 환경 준비

* Python 권장 버전: 3.10 이상.
* 필수 패키지: pygame.
* 에디터/IDE: 타입 힌트/리팩토링 지원(예: VS Code, PyCharm).
* 실행/디버그 설정: 워킹 디렉터리를 프로젝트 루트로 고정, `PYTHONPATH`에 `src/` 포함.

## 2. 폴더 구조(초기)

```
project/
  assets/
    fonts/
    images/
    sfx/
  src/
    app.py            # 엔트리 포인트
    game.py           # 전역 게임 컨텍스트(루프, 시계, 전역 설정)
    core/
      state.py        # Scene/State 인터페이스 및 스택형 관리기
      events.py       # 간단 이벤트 버스(옵저버)
      assets.py       # 리소스 로더(폰트/이미지/사운드 캐시)
      config.py       # 해상도, FPS, 색상, 경로 상수
      timing.py       # 고정/가변 델타 관리, 타이머/트윈 유틸(스텁)
    states/
      menu.py         # 임시 메인메뉴(Play/Exit)
      battle_stub.py  # 전투씬 자리표시자(HUD 더미 렌더)
  data/
    locale/
  README.md
```

## 3. 전역 설정(설계)

* 해상도: 기본 1280×720, 윈도우 모드(전체화면 토글 플래그 준비).
* FPS 타깃: 60.
* 색상 팔레트: UI 기본색(배경, 강조, 텍스트) 상수화.
* 경로 정책: `assets/` 하위 상대경로 + 안전한 캐싱.

## 4. Game 루프 책임 분리

* 초기화: pygame init → 창 생성 → 아이콘/제목 설정 → 첫 Scene 푸시(메뉴).
* 루프:

  * 입력 처리: 글로벌(종료, 전체화면 토글), Scene 위임.
  * 업데이트: `dt`(초 단위) 전달, 고정 스텝(논리) vs 가변 스텝(렌더) 분리 가능.
  * 렌더: 현재 Scene 렌더, 공통 오버레이(HUD/디버그 FPS).
  * 시간 관리: `Clock`으로 FPS 제한, 실제 경과시간 수집.
* 종료: Scene 정리 → pygame quit.

## 5. Scene/State 시스템(스택형)

* 인터페이스(메서드 시그니처 정의):

  * `on_enter(context)`, `on_exit()`
  * `handle_event(event)`, `update(dt)`, `render(surface)`
* 관리기:

  * `push(state)`, `pop()`, `switch(state)`
  * 최상위만 입력/업데이트/렌더 처리.
* 메뉴→전투, 전투→메뉴 흐름 데모 가능해야 함.

## 6. 리소스 로더(캐시)

* 이미지: 파일경로→`Surface` 캐시, 알파/컬러키 옵션.
* 폰트: (이름, 크기)→`Font` 캐시.
* 사운드: 파일경로→`Sound` 캐시, 채널 관리는 추후.
* 오류 처리: 누락 자원에 대한 플레이스홀더/경고 로그.

## 7. 이벤트 버스(옵저버)

* 구독/해지: `subscribe(event_name, callback)`, `unsubscribe(...)`
* 발행: `emit(event_name, **payload)`
* 용도: 씬 간 결합도 낮추기(예: “StartBattle” 이벤트로 전환), HUD 로그, 디버그 메시지.

## 8. 입력 체계(초기)

* 글로벌: ESC로 종료 확인(또는 즉시 종료), F11 전체화면 토글.
* Scene 위임: 마우스/키보드 이벤트는 현재 Scene이 소유.
* 입력 리피트/더블클릭 등은 불필요—추후 손패 드래그 시 확장.

## 9. HUD 더미 구성(전투 스텁)

* 화면 상단: FPS/델타, 빌드/버전 텍스트.
* 중앙: “Battle Stub” 텍스트, 가짜 HP 바(정적 수치).
* 하단: 버튼 두 개(“Resolve”, “Back to Menu”)—동작은 이벤트 버스 또는 스테이트 전환으로 확인.

## 10. 품질 바 및 체크리스트

* 앱 실행 시 윈도우가 뜨고, 메뉴→전투→메뉴가 문제없이 전환된다.
* 60 FPS 근접 유지, 프레임 드랍 시 경고 로그 출력.
* 리소스 로더가 동일 자원 중복 요청 시 캐시 히트 로그를 남긴다.
* 창 크기 변경(선택) 시 Letterbox 또는 Stretch 정책 중 하나를 유지.
* 종료 시 pygame 리소스가 정상 해제된다.

## 11. 향후 확장 포인트(메모)

* 고해상도/저해상도 스케일링 레이어 추가(가상 캔버스 + 블릿 스케일).
* 디버그 콘솔/오버레이(이벤트 수, Scene 스택, 메모리 추정).
* 입력 매핑(키 바인딩) 테이블.



# Step 2 — 전투 모델 기초(도메인 모델 & 상태 머신)

## 목적

“Library of Ruina”-풍 전투를 **데이터 주도형**으로 구현하기 위한 핵심 도메인 객체, 전투 컨텍스트, 라운드 상태 머신의 **개념/책임/인터페이스**를 정리합니다. 본 단계는 **렌더링/입력과 분리된 순수 로직**을 목표로 합니다(테스트 용이성).

---

## 1. 도메인 개요(요약)

* **BattleContext**: 전투 전역 상태(라운드, 엔티티 목록, 무작위 시드, 이벤트 버스).
* **Entity**: 캐릭터(플레이어/적 공통). 스탯, 내성, 슬롯(속도 주사위), 덱/손패/자원.
* **Card**: 페이지(주사위 시퀀스, 코스트, 키워드, 훅).
* **DiceSpec / DiceRoll**: 주사위 정의/결과(공격/수비/보조, 범위, 속성).
* **Deck/Hand/Piles**: 드로우/버림/소멸 스택.
* **Status / Passive**: 버프/디버프 및 상시 효과. 이벤트 훅 기반.
* **TimelineSlot**: 속도 주사위 슬롯(행동 단위), 카드 장착/타깃 할당.
* **EventBus**: on\_round\_start, on\_card\_played, on\_dice\_resolved 등 브로드캐스트.

---

## 2. 데이터 모델(필드/설명)

### 2.1 Entity

* `id: str` — 유니크 식별자.
* `name: str`
* `hp_max: int`, `hp: int`
* `stagger_max: int`, `stagger: int`, `is_staggered: bool`
* `light_max: int`, `light: int` — 코스트 자원.
* `speed_dice_count: int`
* `resist: {slash: float, pierce: float, blunt: float, ranged?: float}` — 피해 배율(예: 0.75, 1.0, 1.5, inf).
* `statuses: list[StatusInstance]`
* `passives: list[PassiveInstance]`
* `deck: Deck`, `hand: Hand`, `discard: Pile`, `exhaust: Pile`
* `slots: list[TimelineSlot]` — 라운드마다 재생성.
* `tags: set[str]` — AI/효과조건(“boss”, “ally”, …).

### 2.2 Deck/Hand/Pile

* `Deck.cards: list[CardRef]` — 순서 보존(셔플 대상).
* `Hand.cards: list[CardRef]` — 손패 크기 제한 및 정렬 규칙 포함.
* `Pile.cards: list[CardRef]` — 버림/소멸.

공통 동작(요지): `draw(n)`, `discard(card)`, `exhaust(card)`, `reshuffle_if_needed()`.

### 2.3 Card (페이지)

* `id: str`, `name: str`, `cost: int`
* `dice: list[DiceSpec]` — 순서형 시퀀스.
* `keywords: set[str]` — e.g., `{"slash","on_clash_win_draw1"}`
* `tags: set[str]` — 빌드/필터용(“offense”, “defense”, “support”…)
* `rarity?: str`, `limit?: int`
* `hooks?: { on_play?, on_hit?, on_clash_win?, on_draw? }` — 심볼/문자열로 참조.

### 2.4 DiceSpec / DiceRoll

* `type: Literal["atk","def","boost"]`
* `min: int`, `max: int` — 포함 범위.
* `attr: Literal["slash","pierce","blunt","ranged","none"]`
* `modifiers?: list[DiceModifierRef]` — 최소값 보정, 재굴림 등.
* `weighting?: str` — 균등/치우침(선택).
* 결과(`DiceRoll`): `value: int`, `winner?: "A"|"B"|"tie"`, `cancelled: bool`.

### 2.5 TimelineSlot (속도 슬롯)

* `owner_id: str`
* `speed_value: int` — 라운드 시작 굴림.
* `card?: CardRef`
* `target?: TargetRef` — `slot_ref` 또는 `entity_ref`.
* `resolved: bool`

### 2.6 Status / Passive (런타임 인스턴스)

* `id: str`, `stacks: int`, `duration?: int`
* `hooks: set[str]` — `on_round_start`, `on_before_roll`, `on_receive_damage` 등.
* `priority: int` — 동시 발동 순서.
* `source?: EntityRef` — 부여자.

---

## 3. 전투 컨텍스트 & 상태 머신

### 3.1 BattleContext

* `rng: Random` — 시드 고정 가능.
* `round: int`
* `entities: list[Entity]` — 진영 구분은 `tags` 또는 `team_id`로.
* `event_bus: EventBus`
* `log: list[str]` — 전투 로그(디버그/리플레이 용).
* `config: BattleConfig` — 드로우/라이트 회복량, 손패 상한 등.

### 3.2 라운드 페이즈(상태 머신)

1. **RoundStart**

   * 라이트/자원 회복, 스태거 회복 일부, 지속효과 틱.
   * 이벤트: `on_round_start(ctx)`
2. **SpeedRoll**

   * 각 `Entity`가 `speed_dice_count` 만큼 굴려 `TimelineSlot` 생성.
   * 이벤트: `on_speed_rolled(entity, slots)`
3. **Targeting**

   * 각 슬롯에 카드 장착/타깃 지정(플레이어/AI).
   * 유효성 검사(코스트, 손패 보유, 타깃 가능 범위).
4. **ClashAssign**

   * 슬롯을 속도 내림차순 정렬 → 가능한 한 **슬롯↔슬롯** 매칭.
   * 남은 슬롯은 비충돌 단독 실행 예약.
5. **Resolve**

   * 매칭 단위로 카드의 주사위 시퀀스를 좌→우 진행.
   * 공격↔공격은 클래시. 공격↔방어/보조는 정의된 상호작용에 맞게 처리.
   * 이벤트: `on_dice_resolved`, `on_card_finished`.
6. **Aftermath**

   * 사망/스태거 판정, 카드 소모/버림 이동.
   * 이벤트: `on_entity_downed`, `on_round_aftermath`.
7. **RoundEnd**

   * 지속시간 감소/만료, 재정리.
   * 승패 조건 체크(모든 적 제거, 웨이브 전환 등).

---

## 4. 규칙(연산 정의)

### 4.1 피해 계산(기본형)

```
raw = dice_value + atk_flat_bonus - def_flat_bonus
raw = max(0, raw)
mult = target.resist[attr]    # 예: slash=1.0
damage = floor(raw * mult)
hp := max(0, hp - damage)
```

* 스태거 피해는 별도(`stagger_damage = f(dice, keywords)`), 스태거면 그 라운드 행동 취소/다음 라운드 일부 회복.
* `on_receive_damage` 훅에서 추가 보정/부가효과 처리.

### 4.2 클래시 규칙(단순화 버전)

* 공격↔공격: 각 주사위 굴림 비교 → 높은 값 승리. 패배 주사위 **파기**(다음 주사위로 진행). 동률은 상호 파기 또는 지정 규칙.
* 공격↔방어: 방어 값만큼 피해 상쇄(초과분만 통과) + 방어 키워드 발동.
* 보조(Boost): 버프/디버프 적용(충돌 시 방해/취소 규칙 정의 가능).

### 4.3 코스트/드로우

* 라운드 시작: `light += base_recover` (상한 적용), `draw(n)`.
* 카드 사용 시: `light -= cost`, 사용 카드 → 기본은 `discard`, 일부는 `exhaust`.

---

## 5. 이벤트 훅 사전(예시)

* 전역: `on_round_start`, `on_round_end`, `on_speed_rolled`, `on_target_locked`
* 카드: `on_play`, `on_before_each_dice`, `on_after_each_dice`, `on_card_finished`
* 엔티티: `on_receive_damage`, `on_deal_damage`, `on_stagger`, `on_downed`
* 상태/패시브: 동일 훅 네임을 공유하며 **우선순위(priority)** 로 정렬 실행.

---

## 6. 유효성 & 에러 처리

* 카드 사용 전 체크:

  * 손패에 존재, `light >= cost`, 대상 합법(`is_valid_target(slot, target)`).
* 슬롯 충돌 매칭:

  * 이미 매칭/해결된 슬롯 제외, 팀 구분 준수, 순환 참조 방지.
* 전투 흐름 안정성:

  * 라운드 내 항상 종료 보장(무한 루프 방지), 엔티티 전원 행동 불가 시 조기 종료.

---

## 7. 직렬화/외부 데이터 스키마(초안)

### 7.1 cards.json

```json
{
  "cards": [
    {
      "id": "slash_basic",
      "name": "기본 베기",
      "cost": 1,
      "dice": [
        { "type": "atk", "min": 3, "max": 7, "attr": "slash" },
        { "type": "atk", "min": 2, "max": 5, "attr": "slash" }
      ],
      "keywords": ["common"]
    }
  ]
}
```

### 7.2 characters.json

```json
{
  "entities": [
    {
      "id": "ally_1",
      "name": "사서",
      "hp_max": 45,
      "stagger_max": 30,
      "light_max": 4,
      "speed_dice_count": 2,
      "resist": { "slash": 1.0, "pierce": 1.0, "blunt": 1.0 },
      "deck": ["slash_basic", "guard_basic", "boost_focus"]
    }
  ]
}
```

---

## 8. 테스트 전략(로직 레벨)

* **유닛**: 피해 계산, 내성 배율, 클래시 승패, 코스트/드로우, 상태 만료.
* **프로퍼티 기반**: 주사위 결과 범위 불변식(`min ≤ value ≤ max`), 손패/덱 합계 보존.
* **시뮬레이션**: 헤드리스 1v1 1,000라운드 자동전투 → 예외/무한루프 탐지.

---

## 9. 확장 포인트

* **내성 단계화**(약점/저항/흡수/무효 → {1.5, 0.75, -X, 0} 등 규칙 테이블).
* **감정/모랄 게이지** 추가(라운드별 보상 주사위).
* **고급 주사위 키워드**: 고정값, 가드 관통, 재굴림(N회), 상한/하한 이동.
* **카드 시너지**: 태그 기반 덱 빌드 보너스.

---

# Step 3 — 속도 주사위 & 타임라인(슬롯 생성/정렬/매칭/타깃팅 규약)

## 목적

라운드마다 생성되는 **속도 주사위 슬롯(TimelineSlot)** 을 기반으로, **카드 장착 → 타깃 지정 → 충돌 매칭 → 실행 예약**까지의 규칙과 인터페이스를 명확히 정의합니다. 본 단계는 **게임 로직의 결정적 흐름**(누가 누구와 충돌하는지)을 확립합니다.

---

# 개념 요약

* **Speed Roll**: 각 `Entity`가 라운드 시작 시 `speed_dice_count` 만큼 주사위를 굴려 **슬롯**을 생성.
* **Equip Phase**: 플레이어/AI가 슬롯별로 **카드**를 장착하고 **타깃**(적 슬롯 또는 적 본체)을 지정.
* **Clash Assignment**: 속도 내림차순으로 슬롯을 순회하여 **슬롯↔슬롯 충돌**을 우선 매칭. 남는 슬롯은 **비충돌 단독 실행**으로 예약.
* **Resolve Queue**: 매칭 결과를 **순서 큐**로 고정(논리 확정), 이후 애니메이션/판정은 큐에 따라 진행.

---

# 데이터 구조(요약)

## Class: `TimelineSlot`

**설명**: 한 라운드에서의 1회 행동 단위.

* `slot_id: str` — 라운드 유니크 식별자.
* `owner_id: str` — 소유 엔티티 ID.
* `speed_value: int` — 속도 주사위 결과.
* `card_ref?: CardRef` — 장착된 카드 참조.
* `target_ref?: TargetRef` — 타깃(슬롯 또는 엔티티).
* `locked: bool` — 장착/타깃이 확정되었는지 여부.
* `matched_with?: str` — 매칭된 상대 슬롯 ID.
* `reservation: Literal["clash","solo","idle"]` — 해결 방식.
* `resolved: bool` — 이미 해결되었는지.

## Type: `TargetRef`

**설명**: 타깃 지정의 두 형태.

* `{"type":"slot","slot_id":string}` — **충돌** 대상.
* `{"type":"entity","entity_id":string}` — **비충돌 단독** 대상.

---

# 페이즈별 API(설계)

## Method: `BattleController.roll_speed(ctx: BattleContext) -> list[TimelineSlot]`

**설명**: 모든 엔티티의 속도 주사위를 굴려 슬롯을 생성.

**매개변수**

* `ctx: BattleContext` — 전투 컨텍스트.

**동작**

* 각 엔티티의 `speed_dice_count`만큼 굴림.
* `on_speed_rolled(entity, slots)` 이벤트 발행.
* 생성 슬롯은 `ctx.timeline`에 등록.

**불변식**

* 한 라운드 내 `slot_id`는 유니크.
* 엔티티당 슬롯 개수 = `speed_dice_count`.

---

## Method: `BattleController.equip_and_target(ctx, assignments: list[EquipOrder]) -> None`

**설명**: 슬롯에 카드 장착 및 타깃 지정(플레이어 입력/AI 결과를 일괄 반영).

**매개변수**

* `assignments: list[EquipOrder]` — 장착/타깃 명세.

**EquipOrder 구조**

* `slot_id: str`
* `card_id: str`
* `target: TargetRef`

**검증 규칙**

* 슬롯 소유자 손패에 카드 존재.
* 코스트(라이트) 충족.
* 타깃 합법성:

  * `slot` 타깃: 반드시 **적 진영**의 **미장착/미매칭이 아님**을 보장(정책 선택 가능).
  * `entity` 타깃: 사망/스태거/타겟 불가 상태가 아님.
* 유효하면 `locked = true`, 라이트 차감, 손패에서 “사용 예정”으로 마킹.

**이벤트**

* `on_card_equipped(slot, card)`, `on_target_locked(slot, target)`.

---

## Method: `BattleController.assign_clashes(ctx) -> ResolvePlan`

**설명**: 속도 내림차순으로 슬롯을 순회하며 충돌을 매칭하고, 남은 슬롯을 단독 실행으로 예약.

**매개변수**

* `ctx: BattleContext`

**알고리즘(권장 규약)**

1. **정렬**: 모든 슬롯을 `speed_value` 내림차순, 동률이면 무작위 시드/소유자 우선 규칙.
2. **루프**:

   * 슬롯 `A`가 이미 `resolved`/`matched`면 스킵.
   * `A.target_ref`가 `slot`이고 대상 `B`가 아직 `matched`가 아니라면:

     * `A ↔ B`를 **충돌 예약**(`reservation="clash"`, `matched_with` 설정, 대칭).
   * 그렇지 않고 `A.target_ref`가 `entity`이면:

     * `A`를 **단독 실행 예약**(`reservation="solo"`).
   * 타깃이 비어있거나 불법이면:

     * 정책 ① 무효화(`reservation="idle"`), ② 최근접 합법 대상 자동 보정(옵션).
3. **결과**: `ResolvePlan`에 `pairs`(충돌쌍)와 `solos`(단독) 목록을 담아 반환.

**불변식**

* 한 슬롯은 최대 **한 번**만 예약.
* 한 슬롯은 동시에 **둘 이상의** 상대와 매칭되지 않음.
* 팀킬 금지(아군↔아군 충돌 없음).

---

## Type: `ResolvePlan`

**설명**: Resolve 단계에서 사용할 **고정 실행 계획**.

* `pairs: list[ClashPair]` — `(slot_a_id, slot_b_id)` 목록. 정렬은 속도 기준.
* `solos: list[SoloAction]` — `(slot_id, entity_target_id)` 목록.

**노트**
이 계획은 **논리 확정**이며, 렌더/애니메이션 시스템은 이 계획을 기반으로 순서만 시각화합니다(판정과 연출 분리).

---

# 타깃팅 규약(상세)

## 1) 플레이어 타깃팅 UX 정책(권장)

* 드래그 앤 드롭:

  * 슬롯 카드 → 적 슬롯: **충돌 타깃**.
  * 슬롯 카드 → 적 본체 패널: **단독 타깃**.
* 시각 검증:

  * 불법 타깃은 붉은 하이라이트와 툴팁(사유 표시: “이미 매칭됨/사거리 불가/스태거 상태” 등).
* 자동 보정(옵션):

  * 목표 슬롯이 이후에 **사라질 위험**(스태거/사망)일 때 자동으로 **본체 타깃**으로 다운그레이드.

## 2) AI 타깃팅 휴리스틱(초안)

* 가능한 경우 **슬롯↔슬롯 충돌**을 선호(상대 강한 카드 무력화 기회).
* `expected_value(card, vs_target_slot)` 기준으로 유리한 충돌만 선택, 불리하면 본체 단독.
* 우선순위: 스태거 임박 대상 > 약점 속성 대상 > 낮은 속도 슬롯.
* 동일 대상 과밀 방지: 이미 집중된 대상이 과도하면 분산.

---

# 경계 조건 및 예외

* **스태거 상태**:

  * 스태거된 엔티티의 슬롯은 **생성하지 않음**(그 라운드 행동 불가).
  * 라운드 도중 스태거 발생 시 **미해결 슬롯을 idle**로 변경(또는 취소).
* **사망 처리**:

  * 매칭 확정 후 타깃이 사망하면:

    * `slot` 타깃: 매칭 해제 → 자동 본체 타깃 변경 시도(가능하면 같은 엔티티, 불가하면 idle).
    * `entity` 타깃: 다른 생존 적에게 자동 재할당(옵션) 또는 idle.
* **동일 속도 동률**:

  * **결정적 우선규칙** 필요: (a) 팀 우선, (b) 엔티티 생성 순, (c) RNG 시드.
* **중복 타깃팅 경쟁**:

  * 다수 슬롯이 동일 적 슬롯을 타깃팅한 경우, **속도 우선**으로 첫 쌍만 충돌, 나머지는 **자동 재탐색** 또는 **본체 단독 변환**.

---

# 이벤트(발행 지점)

* `on_speed_rolled(entity, slots: list[TimelineSlot])`
* `on_card_equipped(slot, card)`
* `on_target_locked(slot, target)`
* `on_clash_assigned(a_slot, b_slot)` — 충돌 매칭 시
* `on_solo_assigned(slot, target_entity)` — 단독 예약 시
* `on_assignment_invalidated(slot, reason)` — 불법·무효 전환

UI/HUD, 로그, 사운드는 위 이벤트를 구독하여 비즈니스 로직과 분리합니다.

---

# 검증 체크리스트

* 라운드마다 `total_slots == sum(entity.speed_dice_count for alive entities)` 성립.
* 모든 슬롯은 `{clash, solo, idle}` 중 정확히 하나의 예약 결과를 가짐.
* `pairs`에 포함된 슬롯은 `solos`에 절대 포함되지 않음.
* 팀킬/자해 매칭이 생성되지 않음.
* **결정성**: 동일 RNG 시드/입력에서 `ResolvePlan` 결과가 항상 동일.

---

# 성능/테스트 포인트

* O(N log N) 정렬 후 O(N) 매칭으로 확정(슬롯 수 N).
* 퍼지 입력 테스트: 무작위 타깃/카드로 10,000 라운드 시뮬 → 예외/무한루프 없음.
* 리플레이 호환: `ResolvePlan`만 저장해도 재현 가능.

---

# 폴더 배치 가이드(코드화 시)

* `src/battle/timeline.py` — 슬롯 생성/정렬/매칭(본 문서의 API들).
* `src/battle/models.py` — `TimelineSlot` 자료구조 및 참조 타입.
* `src/battle/controller.py` — 페이즈 드라이버에서 `timeline` API 호출.
* `src/battle/ai.py` — AI용 타깃팅/장착 전략(플레이어 입력과 분리).

---

# Step 4 — 클래시/판정 리졸버(주사위 굴림·피해·스태거)

## 목적

타임라인에서 확정된 `ResolvePlan`을 입력으로 받아 **주사위 굴림 → 클래시 판정 → 피해/스태거 적용 → 훅(상태/패시브/카드 효과) 실행**까지 일관되게 처리하는 **Resolver 계층**의 사양을 정의합니다. 로직은 결정적이고(시드 기반), 재현 가능해야 합니다.

---

# Class: `Resolver` (Service)

**설명**: 전투 컨텍스트와 실행 계획을 받아 **한 라운드의 판정**을 모두 수행하는 유스케이스 계층.

**주요 책임**

* 주사위 굴림/수정자 적용.
* 공격/방어/보조 상호작용 처리(클래시/비충돌).
* 피해/스태거 계산 및 적용(내성 반영).
* 훅/이벤트 발행 순서 보장.
* 사망/스태거 전이 처리.

---

## Method: `resolve_plan(ctx: BattleContext, plan: ResolvePlan) -> None`

**설명**: `ResolvePlan.pairs`(클래시), `ResolvePlan.solos`(단독)을 **속도 우선 순서**로 모두 처리.

**Parameters**: `ctx: BattleContext, plan: ResolvePlan`

* `ctx`: 전투 전역 상태(엔티티, 이벤트 버스, RNG, 설정).
* `plan`: 이미 확정된 실행 계획(쌍/단독 목록).

**처리 단계**

1. `on_resolve_start(plan)` 이벤트 발행.
2. 각 `ClashPair`에 대해 `resolve_clash_pair(...)` 호출.
3. 각 `SoloAction`에 대해 `resolve_solo_action(...)` 호출.
4. 사망/스태거/라운드 후처리 `on_resolve_batch_end()` 호출.

**불변식**

* 한 슬롯은 정확히 한 번만 해결.
* 동일 입력(+RNG 시드)→동일 결과.

---

## Method: `resolve_clash_pair(ctx, slot_a: TimelineSlot, slot_b: TimelineSlot) -> ClashResult`

**설명**: **카드의 주사위 시퀀스**를 좌→우로 진행하며, 공격↔공격 클래시를 중심 규칙에 따라 처리.

**Parameters**: `ctx: BattleContext, slot_a: TimelineSlot, slot_b: TimelineSlot`

* `slot_a/b`: 서로 매칭된 슬롯(각각 카드 1장 장착).

**클래시 규칙(기본형)**

1. 두 카드의 주사위 시퀀스를 `i` 인덱스로 동기 진행.
2. **타입 매칭**:

   * atk vs atk ⇒ **클래시**: 각 주사위 굴림 비교, 높은 값 승리. 패배 주사위 **파기**(해당 면 소멸). 동률은 **상호 파기**(권장) 또는 정책 선택.
   * atk vs def ⇒ **흡수/차감**: 방어 값만큼 현재 공격 피해 상쇄, 남으면 관통 피해.
   * atk vs boost ⇒ boost가 **방해받아 취소**(정책) 또는 보조 효과만 적용 후 피해는 정상 진행(옵션).
   * def/boost vs def/boost ⇒ 상호 비피해 상호작용(보조/버프 적용, 방어 스택 축적).
3. **다음 주사위**: 승패/파기에 따라 다음 인덱스로 진행. 어느 한쪽의 시퀀스가 먼저 소진되면 상대의 **잔여 주사위는 단독 실행** 규칙을 적용(공격은 타겟 본체에, 방어/보조는 소유자에게).
4. 각 주사위 해석 후 `on_dice_resolved` 이벤트 발행.

**반환**: `ClashResult`

* `winner: "A"|"B"|"tie"|None` — 전체 카드 승패(옵션).
* `dice_log: list[DiceResolveLog]` — 모든 주사위 결과 및 승패 기록.
* `damage_summary: list[DamageEvent]` — 누적 피해/스태거 이벤트.

---

## Method: `resolve_solo_action(ctx, slot: TimelineSlot, target_entity: Entity) -> SoloResult`

**설명**: 충돌 없이 **단독 실행**. 카드 주사위를 순차 수행.

**Parameters**: `ctx: BattleContext, slot: TimelineSlot, target_entity: Entity`

* `slot`: 단독 실행 슬롯.
* `target_entity`: 지정된 본체(적).

**규칙**

* atk 주사위는 순서대로 굴리고 **즉시 피해 적용**.
* def 주사위는 소유자에게 **보호/가드 스택** 등으로 전환.
* boost 주사위는 버프/디버프 부여.

**반환**: `SoloResult` — 주사위 로그/피해 요약 포함.

---

# Method: `roll_and_modify_dice(ctx, owner: Entity, dice: DiceSpec, opposing?: DiceSpec|None) -> DiceRoll`

**설명**: 주사위를 굴리고 **수정자(재굴림/상수보정/상한·하한 이동/최댓값 고정)** 적용.

**Parameters**: `ctx: BattleContext, owner: Entity, dice: DiceSpec, opposing?: DiceSpec|None`

* `owner`: 굴림 주체.
* `dice`: 현재 주사위 정의.
* `opposing`: 클래시 중 상대 주사위(있다면) — 일부 키워드가 상호작용.

**수정자 적용 순서(권장)**

1. **기본 범위 결정**: `[min, max]`.
2. **사전 보정**: 하한/상한 이동(`+/-`), 최소값 보장, **고정 결과** 키워드.
3. **굴림**: 균등분포 또는 가중분포(옵션).
4. **사후 조정**: 재굴림(N회, 더 높은/낮은 값 선택), 클램프.
5. **글로벌/상태 보정**: `on_after_roll` 훅.

**반환**: `DiceRoll { value:int, cancelled:bool, winner?:... }`.

---

# Method: `apply_attack_vs_defense(ctx, atk_roll: DiceRoll, def_roll: DiceRoll, target: Entity) -> DefenseOutcome`

**설명**: **공격 vs 방어** 상호작용. 방어 값으로 피해를 상쇄.

**Parameters**: `ctx: BattleContext, atk_roll: DiceRoll, def_roll: DiceRoll, target: Entity`

* `atk_roll`: 공격 주사위 결과.
* `def_roll`: 방어 주사위 결과.
* `target`: 방어 효과를 받는 대상.

**규칙**

* `effective = max(0, atk_roll.value - def_roll.value)`
* `apply_damage(ctx, source, target, effective, attr=atk_attr)` 호출.
* 방어 키워드(완전방어 시 반격 등)는 훅으로 처리.

**반환**: `DefenseOutcome { blocked:int, overflow:int }`.

---

# Method: `apply_damage(ctx, source: Entity, target: Entity, raw: int, attr: DamageAttr) -> DamageEvent`

**설명**: 내성/버프/디버프를 모두 반영해 **체력 피해**를 적용.

**Parameters**: `ctx: BattleContext, source: Entity, target: Entity, raw: int, attr: Literal["slash","pierce","blunt","ranged","none"]`

* `raw`: 방어/보정 전의 유효 공격 값.
* `attr`: 피해 속성(내성 배율 선택).

**계산 순서(기본형)**

1. `raw = max(0, raw + src_flat_bonus - tgt_flat_reduction)`
2. `mult = target.resist[attr]` (예: 0.75/1.0/1.5/0)
3. `damage = floor(raw * mult)`
4. 상태/패시브 훅: `on_before_damage_apply` → 수정/흡수/반사.
5. `target.hp = max(0, target.hp - damage)`
6. `on_receive_damage`, `on_deal_damage` 이벤트 발행.
7. 사망/다운 검사.

**반환**: `DamageEvent { amount:int, attr, was_lethal:bool }`.

---

# Method: `apply_stagger(ctx, source: Entity, target: Entity, amount: int, reason: str) -> StaggerEvent`

**설명**: 스태거 피해 적용 및 **스태거 상태 전이**.

**Parameters**: `ctx: BattleContext, source: Entity, target: Entity, amount: int, reason: str`

* `amount`: 스태거 게이지 감소량(또는 증가량).
* `reason`: 로그/분석용.

**규칙**

* `target.stagger = max(0, target.stagger - amount)` 또는 누적형 모델 선택.
* 스태거 임계 도달 시 `is_staggered = True`, 그 라운드 **행동 취소** 및 다음 라운드 **부분 회복** 예약.
* `on_stagger` 이벤트 발행.

**반환**: `StaggerEvent { amount:int, became_staggered:bool }`.

---

# Method: `execute_card_hooks(ctx, scope, hook_name: str, payload: dict) -> None`

**설명**: 카드/상태/패시브의 **이벤트 훅**을 우선순위대로 실행.

**Parameters**: `ctx: BattleContext, scope: Literal["global","entity","card","status","passive"], hook_name: str, payload: dict`

* `scope`: 훅 영역(전역/개체/카드/상태/패시브).
* `hook_name`: 예) `on_play`, `on_before_each_dice`, `on_clash_win`, `on_receive_damage`.
* `payload`: 문맥(소스, 타깃, 주사위, 누적 피해 등).

**정책**

* 동일 훅 다수 존재 시 **priority 오름차순** 실행.
* 부작용이 다음 훅에 영향을 미칠 수 있음(상태 스택 변동 포함).

---

# 주사위 타입별 해석(요약)

* **ATK**

  * 클래시: 값 비교 승패 → 패배 주사위 **파기**.
  * 단독: 바로 피해 적용(`apply_damage`) + (선택) 스태거 피해 산출 규칙.

* **DEF**

  * 클래시: 상대 ATK에 **차감**.
  * 단독: 소유자에게 **가드/보호 스택** 적용(일시적 피해 경감).

* **BOOST**

  * 클래시: 기본은 **취소** 혹은 **약화**(게임 디자인 선택).
  * 단독: 버프/디버프 부여(명중률, 다음 주사위 +X 등).

---

# 동시성/순서 규약

* 한 **주사위 해석 단위**가 끝날 때마다:

  1. 훅: `on_after_each_dice` →
  2. 사망/다운 체크 →
  3. 필요시 즉시 전투 종료(모두 사망/승리 조건).
* 한 **카드**가 끝날 때: `on_card_finished` → 드로우/라이트 회복 등의 키워드 처리.
* **배치 끝**: `on_resolve_batch_end` → 라운드 종료 처리로 인계.

---

# 경계 조건 처리

* **타깃 사망 중간발생**: 이후 남은 주사위는 정책에 따라 (a) 자동 재할당(다른 적), (b) 무효화.
* **스태거 중간발생**: 남은 **그 캐릭터의 슬롯**은 idle 전환(라운드 중 행동 불가).
* **면역/무효 내성**: `resist[attr]==0`이면 피해 0, **흡수**가 있다면 체력 회복 처리.
* **동률 정책**: atk vs atk 동률 시 상호 파기(권장), 다른 정책은 **설정값**으로 노출.

---

# 테스트 규격(권장 케이스)

1. **범위 불변식**: `min ≤ roll ≤ max` (수정자 후에도 클램프).
2. **클래시 교환**: 2×ATK 카드끼리 10,000회 시뮬 → 승률/파기 비율 기대범위.
3. **방어 차감**: ATK 8, DEF 5 ⇒ 피해 3(내성 1.0).
4. **내성 배율**: raw 10, resist 1.5 ⇒ 15 피해. 0.75 ⇒ 7(내림).
5. **스태거 전이**: 누적 스태거로 행동 취소/회복 확인.
6. **훅 순서**: on\_before\_roll → roll → on\_after\_roll → apply\_damage → on\_deal/receive\_damage → on\_after\_each\_dice.
7. **결정성**: 동일 시드/입력 → 동일 로그.

---

# 폴더 배치 가이드(코드화 시)

* `src/battle/resolver.py` — 본 문서의 메서드 구현 집합.
* `src/battle/effects.py` — 상태/패시브/키워드 훅 구현.
* `src/battle/events.py` — 이벤트/로그 타입 정의.
* `tests/test_resolver_*.py` — 단위/프로퍼티 테스트.

---

# Step 5 — 자원(라이트)·드로우·턴 흐름 규약

## 목적

라운드 단위로 반복되는 **라이트(코스트) 회복**, **패 드로우/버림/재셔플**, **카드 사용 수명주기**를 일관되게 정의합니다. 전투 모델/리졸버와 결합되는 **검증 규칙**과 **이벤트 시퀀스**를 명확히 합니다.

---

# 핵심 개념

* **라이트(Light)**: 카드 사용 코스트 자원. 라운드 시작에 회복되며 상한(`light_max`) 적용.
* **패 흐름(Piles)**: `deck`(드로우), `hand`(손패), `discard`(버림), `exhaust`(소멸).
* **카드 수명주기**: `hand → (play) → discard|exhaust` (+ on\_play/on\_finish 훅).
* **리필/재셔플 정책**: 드로우 중 덱이 비면 `discard`를 섞어 `deck`으로 이관.

---

# 설정(권장 기본값)

* `base_draw_per_round: int = 3` — 라운드 시작 드로우 수.
* `base_light_recover: int = 1` — 라운드 시작 라이트 회복량.
* `hand_limit: int = 9` — 손패 상한(초과 시 자동 버림 규칙 필요).
* `mulligan_enabled: bool = false` — 전투 시작 시 1회 멀리건 옵션.
* `exhaust_keywords: set[str] = {"consume","banish"}` — 소멸 키워드.
* `auto_reshuffle: bool = true` — 드로우 중 덱 고갈 시 자동 재셔플.

---

# API(설계)

## Method: `turn_round_start(ctx: BattleContext, entity: Entity) -> None`

**설명**: 엔티티의 라운드 시작 처리(라이트 회복, 드로우, 상태 틱 일부 포함).

**Parameters**

* `ctx: BattleContext`
* `entity: Entity`

**동작**

1. `entity.light = min(light_max, light + base_light_recover + bonus_light(entity))`
2. `draw_cards(ctx, entity, base_draw_per_round + bonus_draw(entity))`
3. `on_round_start(entity)` 이벤트 발행(상태/패시브 틱은 별도 훅으로).

**검증**

* 스태거 상태라도 기본 드로우/회복은 수행(정책 가능).

---

## Method: `draw_cards(ctx, entity, n: int) -> int`

**설명**: 최대 `n`장까지 손패로 드로우. 덱 고갈 시 **버림 재셔플**.

**Parameters**

* `n: int` — 요청 장수.

**동작**

1. `drawn = 0`
2. 반복:

   * 덱 비었고 `auto_reshuffle`이면 `reshuffle_discard_into_deck(entity)`
   * 덱 비어있으면 종료.
   * 카드 1장 뽑아 `hand`로 이동(`hand_limit` 검사).
   * `drawn += 1`, `on_card_drawn(entity, card)` 발행.
3. 손패 상한 초과 시: 정책 선택

   * ① **즉시 버림**(마지막에 뽑은 카드부터)
   * ② **드로우 중단**(권장)

**반환**: 실제 드로우 수(`drawn`).

---

## Method: `reshuffle_discard_into_deck(entity) -> None`

**설명**: `discard`를 섞어 `deck`으로. (랜덤 시드 고정)

**규칙**

* `deck.extend(shuffle(discard))`, `discard.clear()`
* `on_deck_reshuffled(entity)` 발행.

---

## Method: `can_play_card(entity, card) -> (bool, Reason)`

**설명**: 카드 사용 가능성 검증.

**검증 항목**

* 손패에 존재?
* `entity.light >= card.cost`?
* **슬롯 장착 제한** 충족? (해당 라운드 이미 사용한 슬롯 수 < `speed_dice_count`)
* 카드별 제약(턴당 1회, 상태 요구 등) 충족?

---

## Method: `reserve_card_for_slot(ctx, slot: TimelineSlot, card: CardRef) -> None`

**설명**: 타깃팅 페이즈에서 슬롯에 카드 장착을 **예약**하고 라이트를 **즉시 차감**(중복 소모 방지).

**정책**

* 장착 취소 시 라이트 **환불** 가능 여부 설정(기본: 타임아웃 전 취소는 환불).

**사이드이펙트**

* 카드 상태: `hand → reserved` (표시만),
* `entity.light -= card.cost`,
* `on_card_equipped(slot, card)`.

---

## Method: `finalize_card_use(ctx, slot: TimelineSlot) -> None`

**설명**: 해당 슬롯이 Resolve 시 실행될 때 **최종 사용 확정**.

**동작**

* `on_play` 훅 실행(카드 키워드/버프 부여).
* 카드의 수명주기를 **discard/exhaust**로 종료 예약.

---

## Method: `complete_card_lifecycle(ctx, entity, card) -> None`

**설명**: 카드 사용 후 더미 이동.

**규칙**

* `exhaust_keywords` 포함 시 → `exhaust`
* 그 외 → `discard`
* `on_card_finished(entity, card)` 발행.

---

## Method: `refund_card(ctx, entity, card) -> None`

**설명**: 장착 취소/무효화로 사용이 발생하지 않은 경우 라이트 환불 및 상태 복원.

**규칙**

* 라운드 내 **한정** 허용.
* 환불 후 카드 상태 `reserved → hand`.
* `on_card_refunded(entity, card)`.

---

# 카드 상태(State) 모델(권장)

* `in_deck` — 덱에 포함
* `in_hand` — 손패
* `reserved` — 슬롯 장착 후 Resolve 대기(라이트 선차감)
* `in_discard` — 버림
* `in_exhaust` — 소멸

> 구현은 리스트 분리로 충분하지만, 디버깅/로그를 위해 상태 필드를 보유하는 것도 유용합니다.

---

# 이벤트 시퀀스(라운드 기준)

1. **RoundStart**
   → `turn_round_start`로 라이트/드로우
   → `on_round_start`

2. **SpeedRoll / Targeting**
   → `reserve_card_for_slot`(라이트 차감)
   → `on_target_locked`

3. **Resolve**
   → `finalize_card_use`(on\_play)
   → 주사위 처리/피해
   → `complete_card_lifecycle`(discard/exhaust)
   → `on_card_finished`

4. **RoundEnd**
   → 상태 지속시간 감소/만료
   → 손패 유지/버림 정책 적용(옵션: “턴 종료 시 자동 1장 드로우” 등)

---

# 정책 옵션(디자인 선택지)

* **손패 유지 정책**

  * 기본: 손패 유지.
  * 대안: 라운드 종료 시 초과 손패 자동 버림(핸드 순환 가속).

* **라이트 상한 초과 보정**

  * 초과치 버림(기본) vs 오버플로 스택(다음 라운드에 보정).

* **멀리건**

  * 전투 시작 시 1회: 원하는 수만큼 선택 → 같은 수만큼 재드로우 → 덱 셔플.

* **드로우 보정**

  * 첫 라운드 최소 1장 공격 보장(태그 기반) 같은 품질 보정.

---

# 오류/경계 처리

* 덱, 버림, 손패 **동일 카드 중복 참조** 금지(이동 시 반드시 한 컬렉션에서 제거 → 다른 곳에 추가).
* 드로우 중 **무한 루프** 방지(덱/버림 모두 비면 즉시 중단).
* 예약 후 대상 사망/스태거로 **슬롯 무효**가 되면:

  * 환불 정책에 따라 `refund_card` 호출.
* 라이트 음수 방지(모든 라이트 변경은 `clamp(0, light_max)`).

---

# 테스트 체크리스트

* **드로우**: 덱 2장, 요청 3장 → 재셔플 후 총 3장 손패.
* **손패 상한**: hand\_limit 9, 현재 8, 드로우 3 → 최종 9(중단 정책).
* **라이트 회복**: light\_max 4, 현재 3, 회복 2 → 최종 4.
* **코스트**: 비용 2 카드 2장 예약, 현재 라이트 3 → 두 번째 예약 실패.
* **환불**: 예약 후 매치 무효 → 라이트 원복, 카드 손패 복귀.
* **수명주기**: `consume` 태그 카드 사용 후 `exhaust` 이동.
* **결정성**: 동일 시드에서 드로우 순서 동일.

---

# 폴더 배치(코드화 시)

* `src/battle/models.py` — Deck/Hand/Pile, Card 상태.
* `src/battle/controller.py` — 라운드 페이즈 드라이버(`turn_round_start`, 예약/확정/완료 호출).
* `src/battle/util/draw.py` — 셔플/드로우 유틸(선택).
* `tests/test_flow_*.py` — 드로우/라이트/환불/수명주기 테스트.

---

# Step 6 — 상태 효과(Status)·패시브(Passive) 프레임워크

## 목적

전투 전반에 걸쳐 적용되는 **버프/디버프(상태)** 와 **항상 활성(패시브)** 를 **이벤트 훅 기반**으로 일관되게 처리합니다.
핵심은 **훅 목록, 우선순위, 중첩/지속시간, 적용/해제 시점**을 표준화하는 것입니다.

---

# 공통 설계

## 인터페이스(개념)

### Class: `EffectBase`

**설명**: Status/Passive의 공통 베이스. 이벤트를 구독해 부작용을 일으킴.

* `id: str` — 정의 ID(데이터 원본 키).
* `owner_id: str` — 효과를 **보유**한 엔티티.
* `source_id?: str` — 효과의 **부여자**(가해자).
* `stacks: int` — 스택형 수치(없으면 1).
* `duration?: int` — 남은 라운드 수(없으면 무기한).
* `priority: int` — **낮을수록 먼저** 실행.
* `tags: set[str]` — 카테고리/상호작용 키워드.
* `enabled: bool` — 일시 비활성 지원(침묵 등).
* `kind: Literal["status","passive"]`

### Hooks(공통 훅 시그니처)

훅 이름은 문자열로 통일, 페이로드는 딕셔너리. 대표 목록:

* **라운드/페이즈**

  * `on_round_start(ctx, owner)`
  * `on_round_end(ctx, owner)`
  * `on_speed_roll(ctx, owner, roll_mutator)` — 속도 주사위 보정자 제공
* **카드/주사위**

  * `on_play(ctx, owner, card, slot)`
  * `on_before_each_dice(ctx, owner, dice, slot, vs)`
  * `on_after_each_dice(ctx, owner, roll, outcome)`
  * `on_clash_win/lose/tie(ctx, owner, slot, vs)`
* **피해/수치 변화**

  * `on_before_damage_apply(ctx, source, target, damage_mutator)`
  * `on_receive_damage(ctx, target, event)`
  * `on_deal_damage(ctx, source, event)`
  * `on_stagger(ctx, target, event)`
  * `on_light_change(ctx, owner, delta_mutator)`
* **상태 자체 수명**

  * `on_apply(ctx, owner, source)` — 최초 적용
  * `on_refresh(ctx, owner, source)` — 재적용 시 갱신
  * `on_remove(ctx, owner, reason)` — 만료/정화/사망

> **Mutator**는 변경 가능한 뷰(ex: `{ add:int, mult:float, clamp_min:int }`)로 전달해, 다수 효과가 순차적으로 값을 수정하도록 합니다.

---

# 실행 순서(우선순위 체계)

1. **스코프별 그룹화**: `card → status → passive → global` (권장)
2. **priority 오름차순** 실행.
3. 동일 priority 내 **정의 순서** 또는 **ID 사전순**으로 결정성 보장.
4. 각 훅 종료 후 **즉시 반영**(다음 훅이 수정 결과를 이어받음).

---

# 상태 스택/지속시간 규칙

## 스택

* 기본: `stacks += incoming_stacks`(상한 존재 시 `min(max_stacks, ...)`).
* 효과 강도 = `base_effect × stacks` (또는 비선형 곡선 가능).
* 일부 상태는 **중첩 금지**(`unique: true`) → 재적용 시 **갱신만** 수행.

## 지속시간

* `duration`(라운드) 단위.
* 감소 타이밍: **RoundEnd**(권장).
* 재적용 시 정책:

  * **갱신형**: `duration = max(old, new)`
  * **연장형**: `duration += new`
  * **고정형**: 처음값 유지(해제 전까지 변동 없음)

## 제거

* `duration == 0` 또는 `stacks == 0` → `on_remove` 후 리스트에서 삭제.
* **정화(purge/cleanse)**: 태그 필터(`debuff`,`dot`)로 일괄 제거 가능.

---

# 충돌 해결(상반 효과 동시 적용)

* 동일 훅에서 **증가(버프)** 와 **감소(디버프)** 가 충돌 시:

  1. priority 낮은 순서로 mutator 누적,
  2. 최종 값에 **클램프** 규칙 적용(예: 피해 최소 0).
* 카테고리 기반 상쇄:

  * `vulnerable`(받는 피해 ×1.25)와 `protection`(고정 -X)은 서로 **곱-합** 순으로 처리:

    * `raw` → 곱셈(배율) → 덧셈(감소/증가) → 클램프.
* **면역 태그**: `immune: ["bleed","burn"]` 보유 시 해당 상태 **적용 자체**를 차단.

---

# 대표 상태/패시브 사양(예시)

### Status: `bleed` (출혈, DOT)

* `tags`: `["debuff","dot","stacked"]`
* **효과**:

  * `on_round_end`: `hp -= stacks` (또는 `ceil(stacks*ratio)`)
  * 피해 발생 후 `stacks -= bleed_decay`(예: 1)
* **재적용**: 스택 가산, 지속시간 갱신형(예: 2라운드 유지)
* **정화**: `debuff` 대상이면 제거 가능.

### Status: `protection` (보호, 고정 피해 감소)

* `tags`: `["buff","shield"]`
* **효과**:

  * `on_before_damage_apply`: `damage_mutator.add -= stacks`
* **소모형**: 피해를 막을 때마다 `stacks` 감소(차감량=소모 정책 가능)
* **지속시간**: 1라운드(라운드 종료 시 제거) 또는 **스택 소진형**.

### Status: `vulnerable` (취약, 배율 증가)

* `tags`: `["debuff"]`
* **효과**: `on_before_damage_apply`: `damage_mutator.mult *= 1.25`
* **지속시간**: N 라운드, 재적용 시 연장.

### Status: `haste` (가속, 속도 주사위 보정)

* `on_speed_roll`: `roll_mutator.add += +stacks`

### Passive: `counter_on_block` (완전 방어 시 반격)

* `tags`: `["passive"]`
* **효과**: `on_after_each_dice`:

  * 만약 `atk_vs_def`에서 **overflow==0**(완전 차단) → 반격(고정 X 피해) 트리거.

### Passive: `resist_profile` (내성 프로필)

* **효과**: `on_before_damage_apply`에서 속성별 배율 변경(캐릭터 고유값).
* 보통 **항상 활성**이므로 duration 없음.

---

# 데이터 직렬화(스키마 초안)

## `statuses.json`

```json
{
  "statuses": [
    {
      "id": "bleed",
      "tags": ["debuff", "dot", "stacked"],
      "priority": 50,
      "stacking": { "max": 99, "policy": "add" },
      "duration": { "type": "rounds", "decay_timing": "round_end", "refresh": "max" },
      "hooks": {
        "on_round_end": [{ "op": "hp_delta", "formula": "stacks" }],
        "on_receive_damage": [{ "op": "stack_add", "value": -1, "clamp_min": 0 }]
      }
    },
    {
      "id": "protection",
      "tags": ["buff", "shield"],
      "priority": 30,
      "stacking": { "max": 99, "policy": "add" },
      "duration": { "type": "rounds", "decay_timing": "round_end", "refresh": "add" },
      "hooks": {
        "on_before_damage_apply": [
          { "op": "damage_add", "value": { "per_stack": -1 } }
        ]
      }
    }
  ]
}
```

## `passives.json`

```json
{
  "passives": [
    {
      "id": "counter_on_block",
      "priority": 40,
      "hooks": {
        "on_after_each_dice": [
          { "op": "if", "cond": "context.overflow==0 && context.type=='atk_vs_def'", "then": [
            { "op": "deal_damage", "target": "opponent", "value": 3, "attr": "blunt" }
          ]}
        ]
      }
    }
  ]
}
```

> **op 기반 DSL**은 선택사항입니다. 초기에는 **파이썬 함수 콜백**으로 구현하고, 추후 데이터화해도 됩니다.

---

# API(관리자)

## Method: `apply_status(ctx, target, status_id, stacks, duration, source) -> StatusInstance`

* 같은 `status_id` 존재 시 **재적용 정책** 수행(`on_refresh`)
* 새로 적용 시 `on_apply` 실행
* 이벤트: `on_status_applied`

## Method: `remove_status(ctx, target, status_id, reason) -> None`

* 인스턴스 제거 전 `on_remove` 실행
* 이벤트: `on_status_removed`

## Method: `tick_statuses(ctx, timing: "round_start"|"round_end"|...)`

* 모든 상태를 순회, 해당 타이밍 훅 실행
* `duration` 감소/만료 처리

## Method: `emit_hook(ctx, hook_name, payload)`

* `owner.statuses + owner.passives` 순서를 지켜 훅 실행
* 우선순위 및 결정성 보장

---

# 성능·안정성 고려

* 훅 실행 시 **예외 격리**: 한 효과가 실패해도 나머지 훅은 계속. 로그 남김.
* **재진입 방지 플래그**: 훅 내부에서 동일 훅을 재귀 호출하는 오작동 방지.
* **메모리**: 상태 인스턴스는 객체 풀링 필요 없음(개수 제한), 단 로그는 롤링 버퍼.

---

# 테스트 체크리스트

* **우선순위**: `vulnerable(priority 20)`와 `protection(priority 40)` → 배율→고정차감 순서대로 적용되는가.
* **스택 감소**: bleed 피해 후 스택 1 감소.
* **지속시간**: round\_end마다 `duration--`, 0에서 제거 및 `on_remove` 호출.
* **면역**: `immune:["bleed"]`가 있는 대상에게 bleed 적용 시 무시.
* **반격 패시브**: 완전 방어 상황에서 반격 피해가 1회만 발생.
* **결정성**: 같은 입력/시드에서 훅 실행 순서/결과가 동일.

---

# 폴더 배치

* `src/battle/effects.py` — 상태/패시브 베이스/도우미/등록 레지스트리
* `src/battle/statuses/` — 구체 상태 구현(또는 데이터 DSL)
* `src/battle/passives/` — 구체 패시브 구현
* `src/battle/events.py` — 훅/페이로드 타입 정의
* `data/statuses.json`, `data/passives.json` — 데이터 버전

---

# Step 7 — AI 설계(카드 선택·슬롯/타깃 결정·난이도 조정)

## 목적

플레이어 입력이 없는 측(적/NPC)이 **타임라인 타깃팅 페이즈**에서 수행할 의사결정(카드 선택, 슬롯 배분, 충돌 여부/대상 선택)을 **규칙 기반(Heuristic) AI**로 정의합니다. 목표는 **실시간 비용이 낮고 결정성이 보장**되며, 난이도 조절이 쉬운 구조입니다.

---

# 구성 요소

## Class: `BattleAI`

**설명**: 한 엔티티의 라운드별 결정을 생성하는 전략 객체.

* `policy: AIPolicy` — 난이도/성향 파라미터 묶음.
* `evaluator: OutcomeEvaluator` — 카드/충돌의 기대값 평가기.
* `target_selector: TargetSelector` — 후보 슬롯/본체 우선순위 산출기.
* `scheduler: SlotScheduler` — 속도 슬롯별 카드 배분/순서 최적화.

---

# 핵심 인터페이스

## Method: `decide_assignments(ctx: BattleContext, entity: Entity) -> list[EquipOrder]`

**설명**: 해당 라운드의 **모든 속도 슬롯**에 대해 카드 장착 및 타깃을 반환.

**Parameters**

* `ctx: BattleContext` — 전투 컨텍스트
* `entity: Entity` — 의사결정 주체

**출력 (`EquipOrder`)**

* `slot_id: str`
* `card_id: str`
* `target: TargetRef` — `{"type":"slot","slot_id":...}` 또는 `{"type":"entity","entity_id":...}`

**절차(권장)**

1. **상태 수집**: 생존 적 목록, 각 적의 슬롯 수/속도/스태거 임박도, 내성.
2. **카드 후보 필터링**: 라이트/제약 충족 + 금지 태그 제외.
3. **슬롯 순회**: 높은 속도 슬롯부터 **탐욕적 할당**(greedy).
4. **타깃 선택**: 충돌 우선 평가 → 불리하면 본체 단독.
5. **리스크 제어**: 과집중/과소/오버코스트 방지 규칙 적용.
6. **검증**: 중복 사용/라이트 음수/불법 타깃 제거 및 대체.

---

# 하위 컴포넌트 상세

## 1) `OutcomeEvaluator`

**목적**: 카드가 특정 대상(슬롯/본체)에 사용될 때의 **기대 효용**을 추정.

### Method: `score_card_vs_slot(ctx, me, card, enemy_slot) -> float`

* **요소**

  * **클래시 승률 추정**: 내 주사위 분포 vs 적 주사위 분포(평균/분산 기반 근사).
  * **파기 기대수**: 승리 시 상대 주사위 파기 기대량.
  * **반격·키워드 기대**: on\_clash\_win, on\_hit 보너스 기대치.
  * **리스크**: 동률/패배 시 내가 파기당할 기대 손실.
* **산식(예시)**

  * `score = w1*E[DMG_out] + w2*E[DiceBreak_enemy] - w3*E[DiceBreak_self] + w4*KeywordBonus - w5*AttrMismatchPenalty`

### Method: `score_card_vs_entity(ctx, me, card, enemy_entity) -> float`

* **요소**

  * **내성 배율** 반영(속성 상성).
  * **스태거 임박 보정**: `+bonus` (마무리/스태거 노리기).
  * **오버킬 페널티**: 기대 피해가 남은 HP를 크게 초과하면 감소.
  * **보조/방어 카드**는 자체 가치 함수(보호 스택, 다음 주사위 버프 등).

> 계산 비용을 O(카드×슬롯/적)로 제한하기 위해 **정확 시뮬레이션 대신 통계 근사**(평균/최빈값/간단 합성분포) 사용을 권장.

---

## 2) `TargetSelector`

**목적**: 타깃 후보 리스트와 **우선순위 점수** 생성.

### Method: `rank_enemy_slots(ctx, me) -> list[(slot_id, priority)]`

* **규칙(기본)**

  1. **높은 속도 슬롯 우선**(충돌 가성비가 큼)
  2. **강 카드 의심 슬롯**(보스/엘리트 가중치)
  3. **방금 타깃이 적은 슬롯** 선호(과밀 방지 반대 규칙)
  4. **스태거 임박 엔티티의 슬롯** 보정

### Method: `rank_enemy_entities(ctx, me) -> list[(entity_id, priority)]`

* **규칙(기본)**

  * 스태거 임박 > 낮은 HP > 약점 내성 > 지원형(힐/버프) 우선 처치

---

## 3) `SlotScheduler`

**목적**: **속도 슬롯별**로 어떤 카드를 할당할지 결정.

### Method: `assign_cards_greedy(ctx, me, my_slots, hand_cards) -> list[(slot_id, card_id, target)]`

* **전략(권장)**

  1. 슬롯을 `speed` 내림차순 정렬.
  2. 각 슬롯에 대해 **공격 카드 우선** 평가:

     * `max(score_card_vs_slot, score_card_vs_entity)` 선택
  3. 남은 슬롯에는 **방어/보조** 배치:

     * 다음 라운드 기대 가치, 생존성 보정(받을 피해 예측 시 방어 우대)
  4. 비용 제어: 잔여 라이트로 다음 슬롯의 **최대 기대가치**가 가능하도록 배분.

### 제약 처리

* **라이트 예산**: 현재 라이트에서 즉시 차감 **시뮬레이션**하며 진행.
* **중복 금지**: 이미 예약된 카드 제외(한 장 1회).
* **유효 타깃 강제**: 슬롯 타깃이 이미 매칭되면 재선택/본체 단독 전환.

---

# 난이도/성향 파라미터 (`AIPolicy`)

| 파라미터               | 의미                | 쉬움(Easy) | 보통(Normal) | 어려움(Hard) |
| ------------------ | ----------------- | -------: | ---------: | --------: |
| `aggressiveness`   | 공격 점수 가중치         |      0.6 |        1.0 |       1.3 |
| `clash_bias`       | 충돌 선호도            |      0.7 |        1.0 |       1.4 |
| `focus_fire_limit` | 동일 대상 집중 상한(슬롯 수) |        1 |          2 |         3 |
| `risk_aversion`    | 불리한 클래시 회피 정도     |      1.2 |        1.0 |       0.8 |
| `defense_weight`   | 생존성 가중치           |      1.3 |        1.0 |       0.7 |
| `stagger_bonus`    | 스태거 임박 대상 보정      |     +20% |       +35% |      +50% |
| `attr_exploit`     | 약점 내성 가중치         |      1.1 |        1.2 |       1.3 |
| `lookahead_depth`  | 간단한 선견(후속 슬롯 영향)  |        0 |          1 |         2 |

**설정 효과**

* **Easy**: 충돌 회피, 방어 다수 사용, 집중 화력 제한.
* **Hard**: 충돌 적극, 약점집중, 저비용 카드로 다슬롯 활용.

---

# 위험 예측(피해 수신 추정)

## Method: `predict_incoming_threat(ctx, entity) -> float`

* 적 슬롯의 타깃팅 경향(히트맵)을 기반으로 **받을 피해 기대값** 근사.
* 보정값 예: 이미 타깃이 몰리는 아군 우선 **방어/보조** 카드 배치.

---

# 규칙 기반 예외 처리

* **스태거/사망 대상**: 타깃 목록에서 즉시 제외.
* **충돌 경쟁**: 동일 적 슬롯 다수 경쟁 시 **속도 높은 슬롯 우선권** 가정 → 하위 슬롯은 본체 단독으로 자동 대체.
* **카드 부적합**: Boost 카드로 충돌 시 취소되는 규칙이면 해당 상황 점수 급감.
* **패 고갈**: 공격 카드가 없으면 방어/보조 자동 배치(생존성 극대화).
* **라이트 부족**: 코스트 높은 카드 미루기; 저비용 연계로 기대값 합 최대화.

---

# 성능/결정성

* **결정성**: 동일 RNG 시드/상태에서 항상 같은 결과.
* **복잡도**: O(S×(C×(E\_slots+E\_entities))) — S(내 슬롯 수), C(손패 수).

  * 전형적 2~~4 슬롯, 손패 3~~9장에서 충분히 경량.
* **캐싱**: 같은 `card×target` 조합의 점수는 **라운드 내 캐시**.

---

# 테스트 체크리스트

1. **라이트 준수**: 예산 초과 없는지.
2. **충돌 품질**: 유리한 클래시 선호, 불리하면 단독 전환되는지.
3. **약점 활용**: 내성 약점 대상에게 속성 맞춰 타깃팅하는지.
4. **스태거 마무리**: 스태거 임박 대상에게 집중 보정이 적용되는지.
5. **과집중 억제**: `focus_fire_limit` 초과 시 분산되는지.
6. **재현성**: 같은 시드에서 동일 `EquipOrder` 목록 산출.
7. **경계상황**: 손패 전부 고비용, 타깃 전원 스태거/사망 등에서도 예외 없이 완료.

---

# 폴더 배치(코드화 시)

* `src/battle/ai.py` — `BattleAI`, `AIPolicy`, `OutcomeEvaluator`, `TargetSelector`, `SlotScheduler`
* `tests/test_ai_*.py` — 정책별 행동 검증, 결정성 테스트
* (선택) `src/battle/ai_rules.json` — 가중치/정책 외부화

---

# Step 8 — UI/피드백 설계(HUD·툴팁·충돌선·애니메이션·로그)

## 목적

전투 로직(이벤트 스트림)을 **명확하게 시각화**하고, 플레이 입력(카드 장착·타깃팅)을 **오류 없이 유도**하며, 결과(주사위·피해·상태)를 **즉시·요약적으로 피드백**하는 UI 체계를 정의합니다. 렌더·입력을 로직과 분리하여 **테스트/유지보수 용이성**을 확보합니다.

---

## 핵심 원칙

* **판정 먼저, 연출은 그 뒤**: ResolvePlan/결과가 확정된 뒤 애니메이션 재생(재현성 보장).
* **정보 과밀 방지**: 요약(HUD) + 상세(툴팁/로그)를 계층화.
* **명확한 affordance**: 가능한/불가능한 조작을 색/아이콘/커서로 즉시 표시.
* **비차단 피드백**: 토스트/상단 로그 등 진행을 막지 않는 알림 우선.

---

## 레이아웃(1280×720 기준 권장)

* **상단 바**

  * 좌: 라운드/턴 표기, 속도 주사위 페이즈 인디케이터
  * 우: FPS/빌드, 일시정지 버튼
* **좌/우 캐릭터 패널(최대 4×4)**

  * 초상/이름, HP/스태거 바, 라이트, 내성 아이콘(슬래시/피어스/블런트)
  * 상태 아이콘(스택 수 표시 배지, 만료 게이지 링)
* **중앙 타임라인 레일**

  * 아군/적군 슬롯 칩(속도 값 큰 순 정렬, 드래그 가능한 카드 소켓)
  * 슬롯의 타깃 상태(라인/아이콘)
* **하단 손패 리본**

  * 카드 타일(코스트 칩, 주사위 시퀀스 미니미터, 키워드 아이콘)
  * 드래그 앤 드롭 / 우클릭 상세 팝오버
* **우측 로그/토스트 스택(세로)**

  * 사건 요약(“A 6 vs 4 승리, 8 피해”, “bleed 2 적용”)
  * 클릭 시 세부 팝업(주사위 히스토그램/훅 순서)

---

## 위젯 사양

### 1) 캐릭터 패널

* **HP/스태거 바**:

  * 색상: HP(초록→노랑→빨강), 스태거(주황).
  * **틱 마커**: 임계치 표시(스태거 임박).
  * **애니메이션**: 피해 시 바 흔들림 + 틱다운 tween.
* **내성 아이콘**:

  * 4단계(흡수/저항/보통/약점)를 아이콘+색(파랑/청록/회색/적)으로 표시.
* **상태 아이콘**:

  * 호버 시 툴팁(설명, 스택, 남은 라운드).
  * DOT류는 **작은 타이머 링**으로 만료감 강조.

### 2) 손패 카드 타일

* **상단 좌측**: 코스트 칩(라이트 부족 시 붉은 배경 + 잠금 아이콘)
* **중앙**: 주사위 시퀀스 미니(●Atk/▲Def/◆Boost + 범위 숫자)
* **하단**: 키워드 배지(소멸/드로우 보너스 등)
* **상태**: normal/hover/dragging/disabled/reserved
* **툴팁(팝오버)**:

  * 큰 주사위 라인(예: \[3~~7 Slash], \[2~~5 Def] …)
  * 상세 텍스트(훅/키워드)와 기대값(평균/분산 간단 표기)

### 3) 타임라인 슬롯 칩

* **내용**: 속도 값, 소유자 아이콘, 장착 카드 미니 아이콘
* **보더 색**: 아군(청), 적군(적)
* **드롭존**: 드래그 중 합법/불법 색상(초록/빨강), 툴팁 사유 표시
* **매칭 상태**:

  * clash 예약: 양 슬롯 가장자리에 **연결 포트** 점등
  * solo 예약: 대상 본체 아이콘 오버레이
  * idle: 회색화 + 느낌표

### 4) 충돌선(라인)

* **스타일**: 베지어 곡선, 아군→적군 방향 화살표
* **색상/펄스**:

  * clash: 청-적 교차 펄스
  * solo: 단색(팀 색)
* **겹침 처리**: 라인 오프셋/곡률 자동 분산
* **결과 반영**: 판정 후 승패에 따른 일시적 색 반전/폭발 스파크

### 5) 로그/토스트

* **로그 항목 포맷**:

  * `[라운드 3] A(속도 12) vs B(속도 10): 6>4 승, 피해 8(슬래시 약점 ×1.5)`
  * 상태 변화: `B bleed +2 (총 5)`
* **토스트**: 중요한 사건(스태거, 처치, 반격)만 큰 배지로 2\~3초 표시.

---

## 이벤트 연동(Observer)

| 이벤트                              | UI 반응                                  |
| -------------------------------- | -------------------------------------- |
| `on_speed_rolled(entity, slots)` | 타임라인 칩 생성, 슬라이드 인                      |
| `on_card_equipped(slot, card)`   | 슬롯 칩에 카드 아이콘 장착 애니메이션                  |
| `on_target_locked(slot, target)` | 충돌선 프리뷰 렌더                             |
| `on_clash_assigned(a,b)`         | 라인 스타일을 clash로 고정                      |
| `on_solo_assigned(slot, target)` | 라인 스타일을 solo로 고정                       |
| `on_dice_resolved(payload)`      | 주사위 결과 팝, 숫자 플로팅 텍스트                   |
| `on_deal/receive_damage`         | HP 바 tween, 히트스파크, 화면 미세 셰이크           |
| `on_stagger`                     | 대상 패널에 큰 “STAGGERED” 배지 + 바 흔들림        |
| `on_status_applied/removed`      | 상태 아이콘 추가/제거, 토스트                      |
| `on_card_finished`               | 카드 타일을 discard/exhaust 영역으로 날아가는 tween |
| `on_round_start/end`             | 상단 인디케이터 스텝 이동, 상태 타이머 감소              |

---

## 입력 UX 규약

* **드래그 앤 드롭**

  * 카드 → 적 **슬롯**: clash 지정
  * 카드 → 적 **본체 패널**: solo 지정
  * 카드 → **아군 본체**: 방어/보조 적용(유효한 경우만 녹색 하이라이트)
* **키보드 보조(옵션)**

  * 숫자키로 카드 선택, 방향키로 타깃 순환, Enter 확정
* **에러/불법 타깃**

  * 붉은 테두리 + 툴팁(사유: 라이트 부족/이미 매칭됨/스태거 등)
* **취소/환불**

  * 슬롯 클릭으로 장착 해제(환불 정책 준수), ESC로 드래그 취소

---

## 애니메이션 가이드(경량 트윈)

* **tween 곡선**: easeOutCubic(피해/카드 이동), linear(프로그레스)
* **시간**: UI 반응 120–250ms, 주사위 팝 300ms, 큰 사건(스태거) 600ms
* **히트스톱**: 큰 피해/처치 시 80–120ms 전체 슬로우
* **성능**: 모든 이펙트는 **비동기 예약**하되, 논리와 분리(판정 완료 → 이펙트 큐 실행)

---

## 접근성/가독성

* **색약 모드**: 팀 색/결과 색에 **패턴/도형** 병행 표시
* **폰트 스케일**: UI 스케일 팩터(0.8–1.4) 전역 적용
* **툴팁 지연**: 150ms 이후 표시, 키보드 초점에도 툴팁 노출
* **진동/사운드(선택)**: 히트/스태거/드로우에 경량 SE

---

## 성능/엔지니어링

* **가상 캔버스**: 내부 960×540 렌더 후 스케일(레터박스)
* **배치 드로우**: 정적 요소(프레임/패널) 캐싱, 라인만 매 프레임 재계산
* **지오메트리 캐시**: 충돌선 경로/오프셋 캐시(타깃 변화 시만 갱신)
* **로깅 레벨**: debug/info/warn 구분, FPS 하락 시 경고 토스트

---

## 테스트 체크리스트

* 타깃팅 불가 상황에서 **드롭 불가**가 확실히 표현되는가.
* ResolvePlan 확정 후 UI가 **계획과 동일한 순서**로 재생되는가.
* HP/스태거/상태 아이콘이 **이벤트에 정확히 동기화**되는가.
* 과도한 라인 겹침이 **충분히 분산**되는가(4v4 시나리오).
* 손패 9장 이상에서 **상한 정책**이 UI에도 반영되는가.
* 60 FPS 근접 유지(중간 스펙 PC) — 애니메이션 활성/비활성 A/B 측정.

---

## 폴더 배치(코드화 시)

```
src/ui/
  hud.py            # 상단바, 캐릭터 패널, HP/스태거/라이트
  handview.py       # 손패 타일, 드래그/툴팁
  timeline.py       # 슬롯 칩, 타임라인 레일
  lines.py          # 충돌선 렌더러
  widgets.py        # 버튼/패널/토스트 공통
  tooltip.py        # 툴팁/팝오버
  themes.py         # 색/폰트/아이콘/스케일 팩터
  fx.py             # 트윈/히트스톱/스크린셰이크
```

---

# Step 9 — 데이터 외부화 & 밸런스(스키마·로더·검증·시뮬레이터)

## 목적

카드/캐릭터/상태/패시브/AI 정책 등을 **JSON 등 외부 데이터**로 관리하여 **반복 튜닝**과 **콘텐츠 확장**을 빠르게 합니다. 데이터의 **정합성 검증**과 **시뮬레이션 기반 밸런싱** 파이프라인을 정의합니다.

---

## 데이터 범주 & 스키마 요약

### 1) `cards.json`

* `cards[]`:

  * `id:string`, `name:string`, `cost:int`
  * `dice:[{type:"atk"|"def"|"boost", min:int, max:int, attr:"slash"|"pierce"|"blunt"|"ranged"|"none", keywords?:string[]}]`
  * `keywords?:string[]` (예: `"consume","draw_on_win","stagger_up"`)
  * `tags?:string[]` (“offense/defense/support”, “starter/elite”)
  * `rarity?:string`, `limit?:int`, `description?:string(locale key)`

### 2) `characters.json`

* `entities[]`:

  * `id`, `name`, `team:"ally"|"enemy"`, `hp_max`, `stagger_max`
  * `light_max`, `speed_dice_count`
  * `resist:{slash:number,pierce:number,blunt:number,ranged?:number}`
  * `deck:string[]`(card ids), `passives?:string[]`, `statuses?:{id,stacks,duration}?`
  * `ai_policy?:string`(난이도/스타일), `portrait?:string(asset path)`

### 3) `statuses.json` / `passives.json`

* 공통: `id`, `priority:int`, `tags:string[]`, `stacking`, `duration?`
* `hooks:{hook_name: op[]}` — 간단 DSL 또는 `impl:string`(파이썬 핸들러 키)

### 4) `ai_policies.json`

* `policies[]`: `id`, 위 Step 7의 파라미터 집합(aggressiveness, clash\_bias …)

### 5) `battle_config.json`

* 라운드 전역 규칙: `base_draw_per_round`, `base_light_recover`, `hand_limit`, `auto_reshuffle`, `tie_policy`, `damage_rounding`, 등.

### 6) `locales/<lang>.json`

* `strings`: 카드명/설명, 상태 설명, UI 텍스트 키-값.

---

## 스키마 검증(Validation)

### JSON Schema(권장 규칙)

* **필수 필드**: `id`, 범위: `min ≤ max`, 코스트 `≥ 0`
* **타입 제약**: enum(주사위 타입/속성), 수치 범위(0–999)
* **참조 무결성**: `deck`의 카드 ID, `passives`/`statuses` ID 존재 검사
* **균형 제약(소프트 룰)**:

  * 카드 한 장의 **기대 피해/방어**가 코스트에 비해 상/하한 초과 시 경고
  * 덱 최소 공격 카드 비율(예: ≥ 30%) 경고
* **중복 검사**: `id` 유일, 이름 중복 경고(로컬라이즈 키 충돌)

### 도구

* `schema/*.json` — JSON Schema 정의
* `validator.py` — 파일 로드 → 스키마 validate → 참조 무결성 체크 → 리포트 출력

---

## 로더(Loader) & 레지스트리(Registry)

### Loader 책임

* 파일 읽기 → 스키마 검증 → **정규화**(기본값 채우기, 키워드 캐논화) → **인스턴스 변환**.
* 에러 수준: `error`(중단) / `warn`(실행은 가능) / `info`.

### Registry

* `CardRegistry`, `StatusRegistry`, `PassiveRegistry`, `AIPolicyRegistry`
* API:

  * `get(id)`, `exists(id)`, `all()`, `find_by_tag(tag)`, `search(predicate)`
* **버전/해시**: 각 데이터 파일의 SHA-256 저장 → 리플레이/세이브 호환성 확인.

### 핫리로드(옵션)

* 개발 모드에서 파일 변경 감지 → 로더 재실행 → 안전한 재바인딩
* **주의**: 전투 중간의 데이터 변경은 **현재 전투에는 적용하지 않음**(세션 경계 적용).

---

## 밸런싱 파이프라인

### 1) 메트릭 정의

* **카드 단위**: 기대 ATK/DEF/BOOST 가치, 코스트 대비 효율, 주사위 분산, 키워드 기대 보너스.
* **덱 단위**: 평균 코스트, 공격/방어 비율, 기대 DPS/TTK(Time To Kill).
* **전투 단위**: 승률, 평균 라운드 수, 평균 피해 수신, 스태거 빈도.

### 2) 시뮬레이터

* `sim/runner.py`

  * 입력: 캐릭터 세트/덱, AI 정책, 라운드 제한, RNG 시드/반복 횟수
  * 출력: 메트릭 집계(JSON/CSV), 로그 샘플(N개)
* 모드:

  * **헤드리스 전투**: UI 없이 N회 반복
  * **미러 매치**: 덱 vs 덱
  * **보스 테스트**: 보스+부관 조합 vs 표준 파티

### 3) 자동 튜닝(반자동)

* 규칙:

  * 승률 목표(예: 50±5%)에서 벗어나면 **코스트 or 주사위 범위**를 소폭 조정
  * 기대값 과다 카드: `min/max`를 -1씩, 또는 `cost +1`
  * 과소 카드: `min/max` +1 또는 키워드 보너스 부여
* 알고리즘:

  * 단순 경사(휴리스틱), 그리드 서치, 또는 Bayesian 최적화(옵션)
* **human-in-the-loop**: 리포트에서 제안 diff를 출력 → 디자이너 승인 후 반영

### 4) 리포팅

* `reports/`에 HTML/CSV:

  * 카드 효율 상위/하위 10, 덱 지표 스파이더 차트
  * 승률 히트맵(난이도×AI 정책), 라운드 길이 분포
* **레드플래그**:

  * 원샷/원턴킬 빈발, 무한 루프 가능성, 소모 카드 과다/부족

---

## 밸런스 가드레일(런타임 안전장치)

* **최대 피해 상한**(한 주사위/한 카드/한 라운드) — 디버그 경고
* **라이트 오버플로**/음수 금지 클램프
* **무한상태 방지**: 재행동/재굴림 키워드 최대 N회 제한
* **턴 제한**: 라운드 N 초과 시 강제 종료/판정(테스트 모드)

---

## 로컬라이제이션(번역) 전략

* **카드/상태 설명 문자열**을 로케일 키로 참조:

  * 카드: `card.<id>.name`, `card.<id>.desc`
  * 상태: `status.<id>.name`, `status.<id>.desc`
* 텍스트 내 **수치 플레이스홀더**:

  * `"Deal {min}~{max} {attr} damage. If clash win, draw {draw}."`
* 런타임 포매팅 시 현재 스택/우선순위/배율을 반영해 **동적 설명** 생성(툴팁 일관성).

---

## 버전 관리 & 호환

* **데이터 버전**: `data/version.json`에 `semver`와 변경 로그
* 세이브/리플레이에 **데이터 해시** 포함 → 로딩 시 불일치 경고/거부
* **마이그레이션 스크립트**: 주요 필드 변경 시 `migrations/`에 변환기 제공

---

## 폴더 구조(데이터/도구)

```
data/
  cards.json
  characters.json
  statuses.json
  passives.json
  ai_policies.json
  battle_config.json
  locales/
    ko.json
    en.json
  schema/
    cards.schema.json
    characters.schema.json
    statuses.schema.json
    passives.schema.json
    ai_policies.schema.json
tools/
  validator.py      # 스키마 검증 + 참조 무결성
  balance/
    runner.py       # 시뮬레이터
    metrics.py      # 메트릭 계산
    autotune.py     # 제안 생성
reports/
  latest/           # HTML/CSV 리포트 산출물
```

---

## 테스트 체크리스트

* **검증 통과**: 잘못된 참조/범위/타입에서 정확한 에러 메시지
* **시뮬레이션 재현성**: 동일 시드 → 동일 승률/로그 샘플
* **오버밸런스 감지**: 극단 카드에 경고 발생(코스트 대비 기대값 초과)
* **로케일 키 누락**: UI가 안전한 플레이스홀더로 대체하고 경고 출력
* **버전 불일치**: 리플레이 로드시 해시 불일치 경고/차단 정책 동작

---

# Step 10 — 확장 요소(선택 기능·고도화 설계)

## 목적

핵심 전투 루프 위에 얹을 **고급 시스템**을 구조적으로 설계해, 콘텐츠 확장·재플레이성·난이도 곡선·품질을 강화합니다. 각 요소는 **모듈화**하여 필요 시 독립적으로 도입합니다.

---

## 1) 내성/속성 상성 고도화

### 개념

* **다단계 내성**: `Absorb(−X 회복) / Endure(0.5×) / Normal(1.0×) / Weak(1.5×) / Ineff(0)`
* **상태 의존 내성**: 상태에 따라 일시적으로 내성 변화(예: `vulnerable` 시 ×1.25).

### 데이터

* `resist_profile`: `{attr: {"kind":"absorb|endure|normal|weak|ineff", "mult": number, "heal": number?}}`
* 전투 중 동적 변경: `temporary_resist_mods[]`.

### API

* `get_effective_resist(entity, attr) -> ResistOutcome { mult, heal, clamp }`
* `modify_resist(entity, attr, delta|override, duration_rounds)`

---

## 2) 감정/모랄(전투 심화 메타)

### 개념

* **감정 게이지**: 피해/격파/클래시 승리로 상승 → **보상 주사위/감정 카드/오라** 획득.
* 팀/개인 두 축 중 택1 또는 병행.

### 데이터

* `emotion_config`: { gain\_rules, thresholds:\[…], rewards:\[dice\_bonus|cards|buffs] }

### API

* `add_emotion(entity|team, amount, reason)`
* `on_emotion_threshold_reached → grant_reward(...)`

---

## 3) 장기전/웨이브 시스템

### 개념

* 여러 **웨이브** 연속 진행, 중간 회복/보상/패시브 전이.

### 데이터

* `encounter.json`: `[wave { enemies:[ids], carryover:{hp%, light, statuses_filter}, rewards }]`

### API

* `start_encounter(encounter_id)`
* `advance_wave(result_summary)` — carryover 규칙 적용
* `on_encounter_complete`

---

## 4) 장비/책장(덱빌드) 확장

### 개념

* **책장/장비**로 **덱 슬롯/패시브/스탯/내성**을 수정.

### 데이터

* `books.json`: `{ id, deck_slots, passive_slots, stat_mods, allowed_cards_tags }`

### 제약

* 덱 검증: 태그 제한, 코스트 상한, 중복 카드 제한.

### API

* `apply_bookloadout(entity, book_id)`
* `validate_deck(deck, ruleset) -> Report`

---

## 5) 난이도 스케일링/적응형 AI

### 개념

* 플레이 성과(승률/TTK/피해량)에 따라 **적응형 보정**(속도 +1, 내성 보정 등).

### 데이터

* `difficulty_curve`: `{ easy|normal|hard: base_mods }`
* `adaptive_rules`: `{ metric: "win_rate", window: N, thresholds: […], mods: […] }`

### API

* `compute_adaptive_mods(session_metrics) -> BattleMods`
* `apply_battle_mods(ctx, mods)` — 라운드/웨이브 시작에 주입

---

## 6) 세이브/로드 & 리플레이(결정적 RNG)

### 원칙

* **결정성**: RNG 시드/소모 순서 + 입력 기록으로 **완전 재현**.

### 데이터

* `savegame`: 세계/진행/컬렉션/난이도
* `battle_replay`: `{ data_hash, seed, inputs[], timestamps?, version }`

### API

* `save_state() / load_state()`
* `record_input(event)` — 타임라인/선택 기록
* `replay_battle(replay_blob)` — UI는 **고정 계획**만 연출

---

## 7) 모드/모딩 지원

### 개념

* **데이터팩** 기반: `data_packs/<pack_id>/*` 병합 로딩.
* 네임스페이스 충돌 방지: `<pack_id>:<asset_or_id>`.

### 도구

* 패키지 스캐너, 스키마 밸리데이터, 충돌 리포트.

### API

* `mount_pack(dir)`, `list_packs()`, `resolve_id(ns_id)`

---

## 8) 성능 최적화

### 프레임/로직

* 로직: **고정 스텝**(e.g., 60Hz) / 렌더: 가변.
* **구조적 공유**: 카드/주사위 정의는 불변 객체 참조.
* **배치 이벤트**: 로그/이펙트 큐를 프레임 경계에서 처리.

### 프로파일링

* 간단 타임라인: resolve 한 싸이클당 ms, 주사위 수, 훅 콜 수.

---

## 9) 테스트 인프라 고도화

### 범주

* **프로퍼티 테스트**: 주사위 분포/클래시 결과 불변성.
* **시나리오 스크립트**: JSON으로 전투 시나리오 정의 → 기대 로그 대조.
* **회귀 방지**: 리플레이 골든 파일 비교.

### 툴

* `pytest` + `hypothesis`(선택), 리플레이 비교용 diff 툴.

---

## 10) 접근성/옵션

### 옵션

* 색약 프리셋, 폰트 스케일, 애니메이션 강도, 히트스톱 OFF, 로그 상세 레벨.

### API

* `Settings` 서비스: observe 패턴으로 UI 즉시 반영.

---

## 11) 사운드/피드백 확장

### 레이어

* **UI SE**(드로우/버튼) vs **전투 SE**(히트/스태거/반격).
* **파라메트릭 오디오**: 피해 크기→볼륨/피치 스케일.

### 이벤트 매핑

* `on_dice_resolved` → “roll pop”, `on_stagger` → “gong”, 처치 → “break”.

---

## 12) 콘텐츠 툴(에디터)

### 목표

* 카드/상태/적/웨이브 시각 편집 & 실시간 밸리데이션.

### 형태

* 간단한 **내장 UI**(pygame) 또는 **외부 웹툴**과 JSON I/O.

---

## 폴더/구성 추가(권장)

```
data_packs/
  core/ ...          # 기본 데이터팩
  mods/ ...          # 사용자 팩
saves/
  slots/             # 세이브 슬롯
  replays/           # 리플레이 기록
tools/
  editor/            # 간단 데이터 에디터(선택)
  prof/              # 프로파일/리포트 스크립트
```

---

## 통합 체크리스트

* 데이터팩 병합 후 **ID/참조 충돌 없음**.
* 리플레이로 전투 **완전 재현**(데미지·주사위 동일).
* 난이도/적응 보정이 **명시적**(UI/로그로 원인 표시).
* 확장 기능은 **옵션 플래그**로 켜고 끌 수 있음(핵심 루프 오염 최소화).
* 모드 로딩 실패 시 **격리**(코어만으로도 실행).

---

# Step 11 — 코드 스캐폴딩(파일 구조·주요 클래스/메서드 명세, Python + pygame)

## 개요

아래는 **Python 3.10+ / pygame** 기반 “Library of Ruina-풍 전투” 프로젝트의 **실행 가능한 골격**을 빠르게 잡기 위한 파일 트리와 **주요 퍼블릭 인터페이스 명세**입니다. 이 단계는 **구현 전 계약(contracts) 정의**가 목적이며, 각 메서드는 *시그니처·파라미터·역할*만 기술합니다. (코드 예시는 요청 시 제공합니다.)

---

## 폴더 트리(권장)

```
project/
  assets/
    fonts/
    images/
    sfx/
  data/
    cards.json
    characters.json
    statuses.json
    passives.json
    ai_policies.json
    battle_config.json
    locales/
      ko.json
      en.json
  src/
    app.py
    game.py
    core/
      state.py
      events.py
      assets.py
      config.py
      timing.py
    states/
      menu.py
      battle.py
    battle/
      models.py
      controller.py
      timeline.py
      resolver.py
      effects.py
      events.py
      ai.py
    ui/
      hud.py
      handview.py
      timeline.py
      lines.py
      widgets.py
      tooltip.py
      themes.py
      fx.py
    util/
      loader.py
      math.py
      tween.py
  tests/
    test_models.py
    test_timeline.py
    test_resolver.py
    test_flow.py
  README.md
```

---

## 실행 진입점

### Module: `src/app.py`

**설명**: 엔트리포인트. 초기화 후 `Game` 실행.

* `main() -> None`
  게임 실행 진입. 환경변수/CLI 옵션 파싱(디버그 플래그).

### Module: `src/game.py`

**설명**: 전역 게임 루프 및 Scene 스택.

* `class Game`

  * `__init__(width: int, height: int, title: str)` — pygame 초기화, 윈도우 생성.
  * `run() -> None` — 메인 루프(입력→업데이트→렌더→tick).
  * `push(state: State) -> None`, `pop() -> None`, `switch(state: State) -> None` — Scene 스택 조작.
  * `quit() -> None` — 정리 및 종료.

---

## 코어 유틸리티

### Module: `src/core/state.py`

**설명**: Scene/State 인터페이스 및 스택 운용 규약.

* `class State`

  * `on_enter(ctx: Game) -> None` — 진입시 초기화.
  * `on_exit() -> None` — 종료시 정리.
  * `handle_event(ev: pygame.event.Event) -> None` — 입력 처리.
  * `update(dt: float) -> None` — 로직 갱신(초 단위).
  * `render(surf: pygame.Surface) -> None` — 렌더링.

### Module: `src/core/events.py`

**설명**: 전역 이벤트 버스(옵저버 패턴).

* `class EventBus`

  * `subscribe(name: str, fn: Callable) -> Subscription`
  * `unsubscribe(sub: Subscription) -> None`
  * `emit(name: str, **payload) -> None`

### Module: `src/core/assets.py`

**설명**: 이미지/폰트/사운드 캐시 로더.

* `load_image(path: str, alpha: bool = True) -> pygame.Surface`
* `load_font(path: str, size: int) -> pygame.font.Font`
* `load_sound(path: str) -> pygame.mixer.Sound`

### Module: `src/core/config.py`

**설명**: 전역 상수/색/경로/옵션.

* `SCREEN = (1280, 720)`, `FPS = 60`, `COLORS = {...}` 등.

### Module: `src/core/timing.py`

**설명**: 시간 관리/타이머.

* `class FixedStepClock`

  * `tick(target_fps: int) -> float` — `dt` 반환.
* `class Timer`

  * `update(dt: float) -> None`, `done: bool`

---

## 상태(씬)

### Module: `src/states/menu.py`

**설명**: 기본 메뉴(Play/Exit).

* `class MenuState(State)`

  * `on_enter(ctx: Game)`, `handle_event(...)`, `render(...)`

### Module: `src/states/battle.py`

**설명**: 전투 씬. 컨트롤러/타임라인/리졸버와 UI 접착.

* `class BattleState(State)`

  * `__init__(seed: int | None = None)`
  * `on_enter(ctx: Game) -> None` — `BattleController` 생성, 데이터 로드.
  * `handle_event(ev) -> None` — 카드 드래그/타깃팅 입력 위임.
  * `update(dt) -> None` — 페이즈 진행/애니메이션 큐.
  * `render(surf) -> None` — HUD/손패/슬롯/라인 렌더.

---

## 전투 로직

### Module: `src/battle/models.py`

**설명**: 도메인 모델(엔티티·카드·덱/패 등).

* `class Entity`

  * `id: str`, `name: str`, `team: Literal["ally","enemy"]`
  * `hp_max: int`, `hp: int`, `stagger_max: int`, `stagger: int`, `is_staggered: bool`
  * `light_max: int`, `light: int`, `speed_dice_count: int`
  * `resist: dict[str, float]`
  * `deck: Deck`, `hand: Hand`, `discard: Pile`, `exhaust: Pile`
  * `statuses: list[StatusInstance]`, `passives: list[PassiveInstance]`
  * `slots: list[TimelineSlot]`, `tags: set[str]`

* `class Deck/Hand/Pile`

  * `cards: list[CardRef]`
  * `draw(n: int) -> list[CardRef]`, `discard(card: CardRef) -> None`, `exhaust(card: CardRef) -> None`

* `class Card`

  * `id: str`, `name: str`, `cost: int`, `dice: list[DiceSpec]`
  * `keywords: set[str]`, `tags: set[str]`

* `class DiceSpec`

  * `type: Literal["atk","def","boost"]`, `min: int`, `max: int`, `attr: str`, `modifiers: list[str]`

* `class TimelineSlot`

  * `slot_id: str`, `owner_id: str`, `speed_value: int`
  * `card_ref: CardRef | None`, `target_ref: TargetRef | None`
  * `locked: bool`, `matched_with: str | None`, `reservation: Literal["clash","solo","idle"]`, `resolved: bool`

* `class StatusInstance/PassiveInstance`

  * `id: str`, `stacks: int`, `duration: int | None`, `priority: int`, `enabled: bool`

### Module: `src/battle/events.py`

**설명**: 전투 이벤트/페이로드 타입 명세.

* `on_round_start(entity: Entity)`
* `on_speed_rolled(entity: Entity, slots: list[TimelineSlot])`
* `on_card_equipped(slot: TimelineSlot, card: Card)`
* `on_target_locked(slot: TimelineSlot, target: TargetRef)`
* `on_clash_assigned(a: TimelineSlot, b: TimelineSlot)`
* `on_solo_assigned(slot: TimelineSlot, target_entity: Entity)`
* `on_dice_resolved(payload: dict)`
* `on_deal_damage(event: DamageEvent)`, `on_receive_damage(event: DamageEvent)`
* `on_stagger(event: StaggerEvent)`
* `on_card_finished(entity: Entity, card: Card)`

### Module: `src/battle/timeline.py`

**설명**: 속도 슬롯 생성·장착·타깃팅·매칭.

* `roll_speed(ctx: BattleContext) -> list[TimelineSlot]`
  라운드 시작, 엔티티별 슬롯 생성.
* `equip_and_target(ctx: BattleContext, orders: list[EquipOrder]) -> None`
  슬롯에 카드/타깃 확정(코스트 차감/검증).
* `assign_clashes(ctx: BattleContext) -> ResolvePlan`
  속도 내림차순 매칭, `pairs/solos` 생성.

### Module: `src/battle/resolver.py`

**설명**: 클래시/비충돌 판정, 피해/스태거/훅.

* `resolve_plan(ctx: BattleContext, plan: ResolvePlan) -> None`
  쌍/단독 실행 순서대로 처리.
* `resolve_clash_pair(ctx, slot_a: TimelineSlot, slot_b: TimelineSlot) -> ClashResult`
* `resolve_solo_action(ctx, slot: TimelineSlot, target: Entity) -> SoloResult`
* `roll_and_modify_dice(ctx, owner: Entity, dice: DiceSpec, opposing: DiceSpec | None) -> DiceRoll`
* `apply_attack_vs_defense(ctx, atk: DiceRoll, defn: DiceRoll, target: Entity) -> DefenseOutcome`
* `apply_damage(ctx, source: Entity, target: Entity, raw: int, attr: str) -> DamageEvent`
* `apply_stagger(ctx, source: Entity, target: Entity, amount: int, reason: str) -> StaggerEvent`
* `execute_card_hooks(ctx, scope: str, hook: str, payload: dict) -> None`

### Module: `src/battle/effects.py`

**설명**: 상태/패시브 훅 프레임워크 및 기본 구현.

* `apply_status(ctx, target: Entity, status_id: str, stacks: int, duration: int | None, source: Entity | None) -> StatusInstance`
* `remove_status(ctx, target: Entity, status_id: str, reason: str) -> None`
* `tick_statuses(ctx, timing: Literal["round_start","round_end"]) -> None`
* `emit_hook(ctx, owner: Entity, hook_name: str, payload: dict) -> None`

### Module: `src/battle/controller.py`

**설명**: 라운드 상태 머신(전투 드라이버).

* `class BattleController`

  * `__init__(rng_seed: int | None = None, config: BattleConfig | None = None)`
  * `start_battle(entities: list[Entity]) -> None`
  * `step_round() -> None` — RoundStart → SpeedRoll → Targeting → Resolve → Aftermath → RoundEnd
  * `submit_player_orders(orders: list[EquipOrder]) -> None` — 플레이어 입력 수신
  * `auto_assign_for(entity: Entity) -> list[EquipOrder]` — AI 대리

### Module: `src/battle/ai.py`

**설명**: 규칙 기반 AI.

* `class BattleAI(policy: AIPolicy)`

  * `decide_assignments(ctx: BattleContext, entity: Entity) -> list[EquipOrder]`

---

## UI

### Module: `src/ui/hud.py`

**설명**: 상단 라운드/인디케이터, 캐릭터 패널.

* `class HUD`

  * `bind(bus: EventBus) -> None` — 이벤트 구독.
  * `update(dt: float) -> None`, `render(surf: pygame.Surface) -> None`

### Module: `src/ui/handview.py`

**설명**: 손패 UI, 드래그 앤 드롭/툴팁.

* `class HandView`

  * `set_cards(cards: list[Card]) -> None`
  * `handle_event(ev) -> list[UserAction]` — 드래그 시작/드롭 결과
  * `render(surf) -> None`

### Module: `src/ui/timeline.py`

**설명**: 슬롯 칩/타임라인 레일.

* `class TimelineView`

  * `set_slots(slots: list[TimelineSlot]) -> None`
  * `render(surf) -> None`

### Module: `src/ui/lines.py`

**설명**: 충돌선 렌더러.

* `class ClashLines`

  * `set_plan(plan: ResolvePlan) -> None`
  * `render(surf) -> None`

### Module: `src/ui/widgets.py`

**설명**: 버튼/패널/토스트.

### Module: `src/ui/tooltip.py`

**설명**: 툴팁/팝오버.

### Module: `src/ui/themes.py`

**설명**: 색/폰트/스케일.

### Module: `src/ui/fx.py`

**설명**: 트윈/히트스톱/셰이크.

---

## 기타 유틸

### Module: `src/util/loader.py`

**설명**: 데이터 로더/스키마 검증 접점.

* `load_cards(path: str) -> dict[str, Card]`
* `load_characters(path: str) -> list[Entity]`
* `load_statuses(path: str) -> dict[str, StatusDef]`
* `load_passives(path: str) -> dict[str, PassiveDef]`
* `load_policies(path: str) -> dict[str, AIPolicy]`

### Module: `src/util/math.py`

**설명**: 난수/분포 유틸.

* `randint_inclusive(rng: random.Random, lo: int, hi: int) -> int`
* `weighted_choice(rng, items: list[tuple[Any, float]]) -> Any`

### Module: `src/util/tween.py`

**설명**: 간단 트윈 함수.

* `tween(value_from: float, value_to: float, t01: float, ease: str = "easeOutCubic") -> float`

---

## 데이터 파일(초기 최소 세트)

* `data/cards.json` — 6장(공격 3, 방어 2, 보조 1)
* `data/characters.json` — 아군 1, 적 1(속도 주사위 2개)
* `data/statuses.json` — bleed, protection, vulnerable
* `data/passives.json` — counter\_on\_block
* `data/ai_policies.json` — easy/normal/hard
* `data/battle_config.json` — draw/light/hand\_limit

---

## 빌드/실행 가이드(요약)

* 가상환경: `python -m venv .venv && . .venv/bin/activate`
* 의존성: `pip install pygame`
* 실행: `python -m src.app`

---

## 품질 체크리스트(스캐폴딩 단계)

* 앱 실행 → 메뉴 표시 → 전투 진입/복귀 가능.
* 컨트롤러 라운드 흐름이 **이벤트 로그**로 출력(콘솔 또는 in-game log).
* 손패/슬롯 드래그 가능(더미 타깃 검증/색 피드백).
* ResolvePlan 생성 후 더미 리졸브(숫자 팝/HP 바 변화 목업).

---

# Step 12 — MVP 구현 스프린트(작업 분해·통합 순서·스모크 테스트)

## 목적

Step 11의 스캐폴딩을 기반으로 **실행 가능한 최소 전투(MVP)** 를 완성하기 위한 **구체 작업 목록**, **통합 순서**, **수동 스모크 테스트 시나리오**, **디버그 툴/로그 정책**을 제시합니다. (코드 예시는 요청 시 제공합니다.)

---

## 1. 작업 분해(우선순위 순)

### A. 핵심 로직(헤드리스 우선)

1. `battle/models.py`

* Entity/Deck/Hand/Pile/Card/DiceSpec/TimelineSlot 자료구조(단순 dataclass 수준).
* 불변식: `min ≤ max`, 팀/ID 유효성.

2. `battle/timeline.py`

* `roll_speed(ctx)` — 속도 슬롯 생성(스태거 제외).
* `equip_and_target(ctx, orders)` — 라이트 차감, 유효성 검사, 예약.
* `assign_clashes(ctx)` — 속도 내림차순 쌍/단독 계획 생성.

3. `battle/resolver.py`

* `resolve_plan(...)` — 쌍→단독 실행 루프.
* `resolve_clash_pair(...)` — atk↔atk 파기/승패, atk↔def 차감.
* `apply_damage(...)` — 내성 1.0 기준, 보호/취약은 나중.
* 스태거는 단순 게이지 임계 발생 시 “그 라운드 잔여 슬롯 취소”.

4. `battle/controller.py`

* 라운드 상태 머신: RoundStart→SpeedRoll→Targeting(임시 AI)→Resolve→Aftermath→RoundEnd.

### B. UI 최소세트

5. `ui/hud.py`

* 라운드/턴 인디케이터, 양 진영 패널(HP/스태거/라이트 바).

6. `ui/handview.py`

* 카드 타일 리스트(코스트/주사위 범위 텍스트만), 드래그 시 **합법/불법** 색상.

7. `ui/timeline.py` + `ui/lines.py`

* 슬롯 칩(속도 표시), 대상 본체/슬롯에 대한 드롭존 하이라이트, 간단 라인.

8. `states/battle.py`

* 입력 라우팅(드래그 시작/종료), `EquipOrder` 구성 → 컨트롤러로 전송.
* 이벤트 구독 → HUD/손패/슬롯 갱신.

### C. 데이터/로더

9. `util/loader.py`

* `load_cards`, `load_characters` 최소 구현(스키마 생략 가능).
* `data/*.json` 초기값(공격3/방어2/보조1, 1v1, 속도2).

### D. 디버그/도구

10. `core/events.py`

* 간단 EventBus, 콘솔 로그 핸들러.
* `DEBUG` 플래그에 따라 이벤트/피해/주사위 로그 출력.

---

## 2. 통합 순서(체크포인트)

* **CP-1: 헤드리스 라운드**

  * 컨트롤러 + 타임라인 + 리졸버만으로 라운드 1회 시뮬, 콘솔 로그 확인.
  * 입력은 임시 AI(`auto_assign_for`) 사용.

* **CP-2: HUD & 타임라인 표시**

  * 전투 씬 렌더링, 슬롯 칩/HP 바 업데이트가 이벤트와 동기화.

* **CP-3: 드래그·타깃팅**

  * 손패에서 카드 드래그→슬롯/본체 드롭 → `equip_and_target` 성공/실패 피드백.

* **CP-4: Resolve 연출 최소화**

  * ResolvePlan 확정 후 숫자 팝 텍스트, HP 바 감소 애니만.

* **CP-5: 에러/경계 처리**

  * 라이트 부족/손패 미보유/스태거 상태/사망 대상 시 안전 동작.

---

## 3. 스모크 테스트 시나리오(수동)

1. **기본 전투 플로우**

* 시작 → 라이트+드로우 표기 확인 → 속도 슬롯 생성 → 카드 2장 장착 → 적 슬롯 하나와 충돌/하나는 본체 단독 → Resolve → HP/로그 확인.

2. **라이트 부족**

* 코스트 높은 카드 연속 장착 시도 → 두 번째 장착 거부 + 경고 툴팁.

3. **방어 차감 확인**

* 적의 공격 슬롯을 방어 카드로 타깃팅 → 피해 0 또는 감소(로그에 차감 수치).

4. **동률/파기 정책**

* atk↔atk 동률 케이스가 나올 때 상호 파기 처리 확인.

5. **스태거 발생**

* 스태거 임계 도달 → 대상의 **잔여 슬롯**이 idle 처리되는지 확인.

6. **사망 처리**

* 본체 사망 이후 라운드 정리 → 승패 조건 처리(적 전멸).

---

## 4. 디버그 로그 포맷(권장)

* 라운드 헤더:
  `[R1] RoundStart: +Light(ally: +1→3, enemy: +1→3), Draw 3`

* 속도:
  `[R1] SpeedRoll: ally[A] slots=[12, 7], enemy[B] slots=[10, 5]`

* 장착/타깃:
  `[R1] Equip: A#s0 <- "Slash Basic"(cost 1) vs B#s0 (clash)`

* 판정:
  `[R1] Clash A#s0[3~7 slash]=6  vs  B#s0[2~6 slash]=4  => A win, break B die`

* 피해/내성:
  `[R1] Damage: A→B 8 slash ×1.0 = 8 HP (B: 32/40)`

* 종료:
  `[R1] RoundEnd: statuses tick, carryover ok`

> 개발 모드에서 파일 `logs/battle_YYYYMMDD_HHMMSS.txt`로 저장(옵션).

---

## 5. 오류/예외 가드

* 예약 전/후 **라이트 음수 금지**(검사+클램프).
* `ResolvePlan`에 **중복 슬롯** 없음(어설션).
* 카드 이동 시 **한 컨테이너에서만** 존재(덱/손패/버림/소멸).
* 엔티티 사망/스태거 시 **해당 슬롯 즉시 무효화**.
* 이벤트 핸들러 예외는 잡아서 로그, 전투 루프는 지속.

---

## 6. 품질 바(완료 기준, DoD)

* 60 FPS 근접 유지(애니 최소 구성에서).
* 1v1 기준 **3라운드 내** 승패가 나오는 테스트 덱 제공.
* 같은 RNG 시드에서 **결정적 로그** 재현.
* 라이트/드로우/코스트/버림 흐름이 스펙과 일치(테스트 통과).
* 모든 사용자 조작(드래그/드롭/취소)에 **즉각 피드백** 제공.

---

## 7. 기술 부채 메모(차후 단계 이관)

* 내성(흡수/무효/약점) 축 확대, 보호/취약/출혈 구현.
* 주사위 수정자(재굴림/최댓값 고정/하한 이동) 도입.
* AI: 기대값 평가 + 분산 제어.
* JSON 스키마/검증/핫리로드.
* 애니메이션/사운드 레이어 정식화.

---

## 8. 최소 자원(에셋/데이터)

* 폰트 1종(라틴+한글), 기본 아이콘 6개(공격/방어/보조/라이트/속도/스태거).
* `cards.json`(6장), `characters.json`(1v1), `battle_config.json`(기본값).
* 이미지 없을 경우 **색상 박스**로 대체(플레이스홀더).

---

## 9. CI/테스트(선택)

* `pytest -q`로 로직 단위 테스트 구동.
* PR 시 `flake8`/`black` 포매팅 체크.
* 실패 시 로그/리플레이 파일 아티팩트 업로드.

---
