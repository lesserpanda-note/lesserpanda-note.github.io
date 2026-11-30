---
name: "lesserpanda-note Technical Journal System"
description: "Modern technical journal design system with cool-tinted paper (#F7F8FA), deep ink (#151922), and cobalt (#3155E7) reserved strictly for active navigation and links."
---

## Overview

**lesserpanda-note**는 정밀한 그리드, 타이포그래피, 여백, 정렬된 메타데이터로 AI 제품다운 신뢰감을 전달하는 현대적 기술 저널 인터페이스입니다.

푸른 기가 아주 살짝 도는 백색(`#F7F8FA`) 지면 위에 짙은 잉크색(`#151922`) 본문을 얹고, 선명한 코발트(`#3155E7`)는 **현재 활성 메뉴와 링크에만** 절제하여 사용합니다. 장식은 얇은 구분선과 단색으로도 식별되는 기하학적 로봇 레서판다 심볼만으로 충분합니다.

## Colors

- **Background (`#F7F8FA`) & Ink (`#151922`):** 눈부심을 줄인 쿨 톤 백색 지면과 16:1 이상의 고대비 잉크 텍스트를 사용합니다.
- **Cobalt (`#3155E7`):** 왼쪽 섹션 내비게이션의 현재 활성 항목, 모바일 활성 메뉴, 기사 원문 링크에만 사용합니다.
- **Hairline Dividers (`#DFE2EF`):** 기사 행과 섹션을 가르는 1px 얇은 선으로 편집 지면감을 만듭니다.

```yaml
colors:
  light:
    primary: "#3155E7"
    on-primary: "#FFFFFF"
    primary-container: "#DDE1FF"
    on-primary-container: "#001257"
    secondary: "#434751"
    on-secondary: "#FFFFFF"
    secondary-container: "#EEF0FD"
    on-secondary-container: "#151922"
    tertiary: "#434751"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#DFE2EF"
    on-tertiary-container: "#151922"
    error: "#B91C1C"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000B"
    background: "#F7F8FA"
    on-background: "#151922"
    surface: "#F7F8FA"
    surface-dim: "#DFE2EF"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F0F2F7"
    surface-container: "#E8ECF4"
    surface-container-high: "#DFE2EF"
    surface-container-highest: "#D5DAE8"
    on-surface: "#151922"
    surface-variant: "#E8ECF4"
    on-surface-variant: "#434751"
    outline: "#5A5E69"
    outline-variant: "#DFE2EF"
    inverse-surface: "#151922"
    inverse-on-surface: "#F7F8FA"
    inverse-primary: "#B9C3FF"
    warning: "#855300"
    on-warning: "#FFFFFF"
    warning-container: "#FFDDB8"
    on-warning-container: "#2A1700"
    info: "#3155E7"
    on-info: "#FFFFFF"
    info-container: "#DDE1FF"
    on-info-container: "#001257"
  dark:
    primary: "#B9C3FF"
    on-primary: "#00228A"
    primary-container: "#3155E7"
    on-primary-container: "#FFFFFF"
    secondary: "#C3C6D3"
    on-secondary: "#151922"
    secondary-container: "#2C303A"
    on-secondary-container: "#DFE2EF"
    tertiary: "#C3C6D3"
    on-tertiary: "#151922"
    tertiary-container: "#2C303A"
    on-tertiary-container: "#DFE2EF"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000B"
    on-error-container: "#FFDAD6"
    background: "#151922"
    on-background: "#F7F8FA"
    surface: "#151922"
    surface-dim: "#151922"
    surface-bright: "#2C303A"
    surface-container-lowest: "#0F1219"
    surface-container-low: "#181C25"
    surface-container: "#1E222D"
    surface-container-high: "#2C303A"
    surface-container-highest: "#363B47"
    on-surface: "#F7F8FA"
    surface-variant: "#2C303A"
    on-surface-variant: "#C3C6D3"
    outline: "#8D909C"
    outline-variant: "#2C303A"
    inverse-surface: "#F7F8FA"
    inverse-on-surface: "#151922"
    inverse-primary: "#3155E7"
    warning: "#FFB95F"
    on-warning: "#472A00"
    warning-container: "#653E00"
    on-warning-container: "#FFDDB8"
    info: "#B9C3FF"
    on-info: "#00228A"
    info-container: "#0033C1"
    on-info-container: "#DDE1FF"
```

## Typography

한영 혼합 기술 제목과 한국어 요약, 그리고 KST 타임스탬프·CVE 식별자가 어우러지는 환경에 맞춰 3종의 Google Fonts를 사용합니다.

- **Display / Headline (`Archivo`):** 영문 기술 키워드와 섹션 헤더에 단단하고 지적인 그로테스크 인상을 부여합니다.
- **Title / Body / Label (`Noto Sans KR`):** 한국어 요약과 한영 혼합 문장에서 균일한 무게감과 높은 판독성을 유지합니다.
- **Mono (`Source Code Pro`):** KST 시각, CVE 번호, 기사 건수 카운터 등 정밀한 메타데이터에 `tabular-nums`와 함께 적용합니다.

```yaml
typography:
  display-lg:
    fontFamily: "Archivo"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Archivo"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Archivo"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Archivo"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.1px
  headline-sm:
    fontFamily: "Archivo"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Noto Sans KR"
    fontSize: 18px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: -0.2px
  title-md:
    fontFamily: "Noto Sans KR"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.1px
  title-sm:
    fontFamily: "Noto Sans KR"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Noto Sans KR"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Noto Sans KR"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Noto Sans KR"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Noto Sans KR"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Noto Sans KR"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Noto Sans KR"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-md:
    fontFamily: "Source Code Pro"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Source Code Pro"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

8px 기본 그리드(미세 간격은 4px)를 따릅니다.

- **데스크톱 (`1440px`):** 왼쪽 고정 섹션 내비게이션(`240px`)과 최대 폭 `760px`의 본문 컬럼을 배치해 한 줄당 45~75자 내외의 이상적인 읽기 폭을 유지합니다.
- **모바일 (`390px`):** 상단 브랜드 헤더 아래에 5개 섹션으로 이동하는 가로 스크롤 스티키 메뉴를 두고, 본문은 `16px` 좌우 여백의 단일 컬럼으로 흐릅니다.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

뉴스레터의 지면감을 살리기 위해 그림자(`box-shadow`)와 글래스모피즘(`backdrop-blur`)을 사용하지 않습니다. 계층은 **표면 톤의 미세한 차이**(`surface` → `surface-container-low` → `surface-container`)와 **1px 얇은 구분선(`outline-variant`)**으로만 구분합니다. 키보드 포커스 시에는 명확한 2px 러스트 오렌지 아웃라인을 표시합니다.

## Shapes

텍스트 중심의 단정한 인상을 위해 모서리 반경은 절제된 크기를 사용합니다. 입력창과 아코디언 패널은 `8px`, 배지와 필터 칩은 `6px` 또는 `full`을 사용합니다.

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  xl: 16px
  full: 9999px
```

## Motion & Micro-interaction

인터랙션은 빠르고 절제되어 있습니다. 필터 전환, '자세히' 아코디언 토글, 링크 호버는 즉각적인 색상·투명도 변화(`100ms`)로 반응하며, `prefers-reduced-motion`을 존중합니다.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  panel-expand:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **언어 분리 원칙:** 모든 UI 레이블, 섹션 제목, 필터, 요약문, 안내 문구는 **한국어**로 작성합니다. 단, 기사 원문 제목, 출처명(예: `Spring Blog`, `InfoQ`, `AWS Security Bulletin`), 기술 카테고리명(`Java`, `Spring`, `DataScience` 등), CVE 식별자는 **원문 그대로** 유지합니다.
- **날짜 및 시각:** 모든 날짜와 시각은 **KST** 기준으로 표기합니다(예: `2026.11.30 (월) · KST`, `07:15 KST`).
- **행동 중심 레이블:** '자세히', '원문 읽기', '더 보기', 'Medium·Low 숨기기' 등 결과가 명확한 동사·명사구 레이블을 사용합니다.
- **빈 상태 및 결과 안내:** 검색 결과가 없을 때는 검색어 초기화나 다른 키워드 제안을 한 줄로 안내합니다.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Accordion** → `@components/accordion.html` — `accordion-single`, `accordion-group`
- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Searchbar** → `@components/searchbar.html` — `searchbar-standard`, `searchbar-with-suggestions`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
