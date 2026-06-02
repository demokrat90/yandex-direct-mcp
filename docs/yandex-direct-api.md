# Yandex.Direct -- Complete Reference

Sources: yandex.ru/support/direct/, yandex.ru/dev/direct/
Last updated: 2026-04-14

## API Documentation

- **API Portal:** https://yandex.ru/dev/direct
- **API v5 Reference (все сервисы):** https://yandex.ru/dev/direct/doc/ref-v5/concepts/about.html
- **Лимиты и баллы:** https://yandex.ru/dev/direct/doc/ru/concepts/units
- **Справка для рекламодателей:** https://yandex.ru/support/direct/

> **Не хватает функции в MCP?** Расширяй сервер — добавляй инструменты в `yandex_direct/tools.py`.

---

## 1. Campaign Types

### 1.1 Единая перфоманс-кампания (ЕПК / Unified Performance Campaign)

The primary performance campaign type. Replaces legacy text-image, dynamic ads, and smart banner campaign types. All new performance campaigns should use this type.

**Placements:** Yandex Search, Yandex Advertising Network (РСЯ), Yandex Maps, Telegram channels. Desktop, mobile, tablet.

**Ad formats within one campaign:**
- Текстово-графическое (text-graphic)
- Комбинаторное (combinatorial -- system assembles variants from provided elements)
- Нейрообъявление (neural ad -- AI-generated from site content)
- Товарное объявление (product ad -- auto-generated from feed)
- Объявление для страниц каталога (catalog page ad)
- Графическое объявление (graphic/image ad -- networks only)

**Bidding strategies:**
- Максимум кликов (Maximum Clicks) -- automatic CPC
- Максимум кликов с ручными ставками (Maximum Clicks with Manual Bids) -- search only
- Максимум конверсий (Maximum Conversions) -- CPA optimization
- Максимум прибыли (Maximum Profit) -- beta, revenue optimization

**Structure:** Campaign > Ad Groups (up to 1000) > Ads (up to 50 per group). Each group has independent targeting.

**Targeting at group level:** Geography, autotargeting, keywords, interests & habits, audience segments, offer retargeting, content type, negative keywords.

### 1.2 Товарная кампания (Product Campaign)

Simplified campaign for e-commerce. System auto-generates ads from website/feed for products, catalog pages, and the store.

**Placements:** Yandex Search (Product Gallery, text banners), РСЯ (interactive banners).

**Bidding:** Pay-per-conversion or pay-per-click. Weekly budget. System optimizes weekly, needs several weeks learning + minimum 10 conversions/week.

**Feed:** YML or CSV. System auto-crawls site pages as alternative.

### 1.3 Мастер кампаний (Campaign Master / Wizard)

Simplified campaign creation tool for website/app/Telegram promotion. AI auto-selects up to 5 headline variants and 3 text variants.

**Placements:** Search + РСЯ.

**Bidding options:**
- Maximize clicks (CPC)
- Maximize conversions with average CPA target (weekly average)
- Maximize conversions with fixed price (pay-per-conversion)

**Features:** Neuro Ads (AI-generated, up to 20 auto-created), auto-optimization of element combinations, site monitoring.

### 1.4 Медийная кампания (Display / Brand Campaign)

Branding-focused with CPM pricing. Two pricing models: auction CPM (from 5 RUB/1000 impressions) and fixed CPM for premium placements.

**Formats:**
- HTML5 banners
- Static banners (GIF, PNG, JPEG)
- Video ads
- Video banners
- Connected TV (beta)

**Placements:** Yandex services, РСЯ, Video Network (Kinopoisk, 37M+ monthly users), new browser tabs, Connected TV.

**Targeting:** Internet interests, income level, gender & age, website interaction history (retargeting), location visits, keyword targeting.

**Viewability:** Impression counted only when 50%+ of banner area visible for 1+ seconds (30%+ for banners over 242,500 pixels).

**Frequency cap:** Cross-device, up to 30 days.

### 1.5 Баннер на поиске (Search Banner)

CPC-priced display ad shown to the right of Yandex search results. Only one banner per page.

**Specifications:**
- Size: 240x400 pixels
- File formats: JPG, PNG, GIF
- Max file size: 120 KB
- One creative per ad

**Placements:** Yandex, Rambler, Mail.ru search results. Does not display alongside Product Gallery.

**Bidding:** Максимум кликов (Maximum Clicks).

### 1.6 Реклама мобильных приложений (Mobile App Promotion)

For iOS (App Store), Android (Google Play), and RuStore apps.

**Placements:** Mobile search, РСЯ (mobile/tablet/desktop), Connected TV, Yandex TV, Video Network.

**Ad formats:** Text ads, image ads, graphic ads, video ads -- all within one campaign.

**iOS limit:** Max 10 campaigns per app (any status except archived).

**Bidding:**
- Оптимизация конверсий (Conversion Optimization)
- Оптимизация кликов (Click Optimization)

**Tracking:** SKAdNetwork for iOS 14.5+.

### 1.7 Смарт-баннеры (Smart Banners) -- legacy, migrating to ЕПК

Interactive banners with dynamic content. Targets users who viewed products on your site (retargeting) or similar products (prospecting).

**Requirements:** Feed (YML/CSV) or website URL. System auto-generates per-product ads.

**Bidding:** CPC-based, automatic.

**Note:** Being replaced by ЕПК product/catalog ad formats.

### 1.8 Динамические объявления (Dynamic Ads) -- legacy, migrating to ЕПК

Auto-generated text ads from website pages or product feed. System creates headlines and selects landing pages automatically.

**Source:** Website crawl or YML/CSV feed. Feed max 512 MB.

**Note:** Replaced by ЕПК product ads.

### 1.9 Медийные кампании с фиксированной ценой (Fixed CPM Campaigns)

Premium branding placements with guaranteed impression volumes.

**Types:**
- Баннер под поисковой строкой (Search bar banner)
- Премиальный баннер в поиске (Premium search banner)
- Мини-баннер в поиске (Mini search banner)
- Видеобаннер на поиске (Video banner in search)
- Премиальный билборд (Premium billboard)
- Обложка (Cover branding)
- Реклама на сервисах Яндекса (Yandex services media ads)

### 1.10 Подписчики в Telegram-канал (Telegram Subscribers)

Campaign type for growing Telegram channel subscribers via Yandex ads.

---

## 2. Ad Formats & Character Limits

### 2.1 Текстово-графическое объявление (Text-Graphic Ad)

The core ad format for search and networks.

| Field | Limit | Notes |
|-------|-------|-------|
| Заголовок 1 (Title 1) | 56 chars | Including spaces & punctuation. Max single word: 22 chars |
| Заголовок 2 (Title 2) | 30 chars | Max 15 punctuation marks. Max single word: 22 chars. Display NOT guaranteed |
| Текст объявления (Ad text) | 81 chars | Max 15 punctuation marks. Max single word: 23 chars. May be truncated by placement |
| Отображаемая ссылка (Display link) | 20 chars | Excluding domain. Allowed: letters, digits, `-`, `No`, `/`, `%`, `#` |
| URL | 1,024 chars | Including protocol |
| Трекинговая ссылка (Tracking URL) | 1,024 chars | Including protocol |

**Character counting rules:**
- Spaces and punctuation count toward limits
- Punctuation capped at 15 marks per field (Title 2, Text)
- Display link: spaces/underscores auto-convert to hyphens; consecutive special chars merged

### 2.2 Комбинаторное объявление (Combinatorial Ad)

System auto-assembles multiple variants from provided elements.

| Element | Max count |
|---------|-----------|
| Titles | Up to 7 |
| Texts | Up to 3 |
| Images | Up to 5 (multiple aspect ratios recommended) |
| Videos | Up to 6 (recommend 16:9, 4:5, 1:1) |

Character limits per element: same as text-graphic ad.

### 2.3 Нейрообъявление (Neural Ad)

AI-generated based on page content and organization info. Up to 20 auto-generated per campaign in Campaign Master.

### 2.4 Графическое объявление (Graphic/Image Ad)

Image-only ad for networks (РСЯ).

**Supported sizes (pixels):**
240x400, 300x250, 300x500, 300x600, 320x50, 320x100, 320x480, 336x280, 480x320, 728x90, 970x250

**File requirements:**
- Max file size: 512 KB
- Formats: JPG, PNG, GIF
- Recommended: 2-3x dimensions for high-density displays

**HTML5 banners:**
- Max archive: 3 MB (ZIP)
- Max 20 files per archive
- Max index.html: 150 KB
- Supported sizes: 160x600 through 1000x120
- Click routing via `yandexHTML5BannerApi.getClickURLNum(1)`
- No video, audio, or obfuscated code

### 2.5 Баннер на поиске (Search Banner)

- Size: 240x400 px
- Formats: JPG, PNG, GIF
- Max file: 120 KB
- One creative per ad

### 2.6 Объявление для мобильного приложения (Mobile App Ad)

| Field | Limit |
|-------|-------|
| Title | 56 chars, max word 22 chars |
| Ad text | 75 chars, max word 23 chars |
| URL / tracking URL | 1,024 chars each |

### 2.7 Медийные баннеры на сервисах Яндекса

**Graphic banners:** 300x600, 240x400, 300x250, 300x300 px. Max 512 KB. JPG/PNG/GIF.

**HTML5 banners:**
- Desktop: 300x600 + 240x400 (2 creatives required)
- Mobile: 300x250 + 300x300 (2 creatives required)
- Cross-platform: all 4 sizes (4 creatives required)
- Max: 512 KB per banner, index.html <150 KB, max 20 files

### 2.8 Премиальный баннер в поиске (Premium Search Banner)

640x268 pixels. Max 1 MB.

---

## 3. Ad Extensions & Elements

### 3.1 Быстрые ссылки (Sitelinks)

| Parameter | Value |
|-----------|-------|
| Title | Max 30 chars |
| Description | Max 60 chars |
| Max count per ad | 8 |
| Allowed chars | Letters, numbers, symbols except `!`, `?`, `[`, `]`; no emojis |

**Display rules:**
- Search + networks (РСЯ + external)
- Number of displayed links varies by platform/device
- Descriptions shown only in extended format on desktops/tablets
- Links must lead to different pages (or different sections of single-page sites)
- Display order follows addition sequence

### 3.2 Уточнения (Callouts)

| Parameter | Value |
|-----------|-------|
| Max per callout | 25 chars (including spaces) |
| Max callouts per ad/group/campaign | 50 |
| Total length (desktop) | 132 chars |
| Total length (mobile) | 76 chars |

**Rules:**
- Shown in additional line at bottom of ad
- Display on search + networks
- May be shown in any order
- Cannot be edited -- must delete and recreate
- Three levels: campaign > group > ad (lower overrides higher)

### 3.3 Отображаемая ссылка (Display Link)

- Max: 20 chars (excluding domain)
- Allowed: letters, digits, `-`, `No`, `/`, `%`, `#`
- Spaces/underscores auto-convert to hyphens
- Default: ad headline if left blank

### 3.4 Промоакция (Promotional Offer)

| Parameter | Value |
|-----------|-------|
| Promo types | Скидка, Выгода, Кешбэк, Подарок, Бесплатно, Рассрочка 0% |
| Promo code | Max 16 chars |
| Description | Min 3, max 45 chars (including type + code text) |
| Numeric value | Whole number, >0, max 100 (%) or 1,000,000 (currency) |
| Max per account | 1,000 promotions |
| Per campaign | One promotion (groups can have individual ones) |

**Date options:**
- Both dates: displays during period only
- End date only: countdown timer in РСЯ; removes after expiration
- No dates: displays continuously

**Restrictions:** Domain must match ad URL. Moderation required.

### 3.5 Виртуальная визитка / Организация (vCard / Organization)

Contact info from Yandex Business or manually created. Shows on search as contact information. Includes address, phone, hours.

### 3.6 Цена в объявлении (Price)

Can be added in ЕПК ads. Required for Product Gallery display. Shows price with currency denomination.

### 3.7 Кнопка действия (Action Button)

Attracts attention and drives user interaction. Available in ЕПК ads.

### 3.8 Карусель (Carousel)

| Parameter | Value |
|-----------|-------|
| Images | 2--10 slides |
| Min size | 450 px per side |
| Max file size | 10 MB per image |
| Formats | JPG, PNG, GIF (first frame only) |
| Aspect ratio tolerance | Difference between slides <0.15 |

**Display:** РСЯ with Smart Design + Yandex services.

### 3.9 Видео (Video in Ads)

| Parameter | Value |
|-----------|-------|
| Duration | 5--60 seconds |
| File size | Max 100 MB |
| Formats | MP4, WebM, MOV, QT, FLV, AVI |
| Resolution | Min 360p, recommended 1080p |
| Aspect ratios | 16:9, 1:1, 9:16 |
| Frame rate | Min 20 fps |
| Video codecs | H.264, VP6F, VP8, Theora |
| Audio | Min 44 kHz, 16 Kbps, stereo. Codecs: AAC, MP3, Vorbis |
| Video tracks | 1 |
| Audio tracks | 1 |

**Non-skippable video:** max 15 seconds.
**Product video (ЕПК/Product campaigns):** MP4 only, 5--45 seconds.

---

## 4. Images

### 4.1 ЕПК (Unified Performance Campaign)

| Parameter | Value |
|-----------|-------|
| Standard (1:1 to 4:3 / 3:4) | 450--5,000 px per side |
| Wideformat (16:9) | 1,080x607 to 5,000x2,812 px |
| Max file size | 10 MB |
| Formats | JPG, PNG, GIF (first frame only) |
| Recommended | 1,080--5,000 px |

### 4.2 Мастер кампаний (Campaign Master)

Same aspect ratios and pixel ranges. Max file: 4 MB (standard), 10 MB (mobile app). Formats: JPG, PNG, GIF (mobile apps: JPG/PNG only).

### 4.3 Best Practice

Upload two variants per ad: standard (1:1 to 4:3) AND wideformat (16:9) for maximum placement coverage. If only one image, use 4:3 ratio.

---

## 5. Targeting

### 5.1 География показов (Geo Targeting)

**Selection methods:**
- Region tree (countries > regions > cities). Min population: 1,000
- Map-based with address + radius: 0.5--10 km, max 100 addresses per group
- Region exclusions (can exclude sub-regions from parent)

**Location determination:** IP address, Yandex local settings, Crypta technology (90-day behavior patterns).

**Расширенный геотаргетинг (Extended Geo Targeting):** Enabled by default.
- Search: matches region names in queries + regular user location
- Networks: regular location regardless of current position
- Does NOT apply to Russian search network partner sites

### 5.2 Временной таргетинг (Time Targeting / Schedule)

- Default: 24/7 (круглосуточно)
- Min required: 8 hours per week
- Configuration: templates or manual hour/day grid
- Timezone: one per campaign (schedule display only; statistics always Moscow time)
- Holiday management: custom schedule or disable on holidays
- Hourly bid adjustments: 0--200% (0% = no display; 100% = base bid)
- Changes take up to 180 minutes to apply

### 5.3 Устройства (Devices)

Bid adjustments by device type: smartphones (iOS/Android), tablets, desktops, Connected TV. Range: -100% to +1200%.

### 5.4 Пол и возраст (Gender & Age)

Bid adjustments range: -100% to +1200%.

### 5.5 Платежеспособность (Solvency / Income)

Three tiers: top 1%, 2--5%, 6--10% by spending capacity. Adjustment range: -100% to +1200%.

### 5.6 Интересы и привычки (Interests & Habits)

Based on Crypta technology: search queries, visited sites/apps, shopping preferences, Yandex Maps data. Real-time updates.

- Max 30 conditions, combined with OR logic
- **Networks only** -- does not work on search
- Configure via YandexGPT-based suggestions

### 5.7 Сегменты аудитории (Audience Segments)

Combine Yandex Metrica goals + Metrica segments + Yandex Audiences segments.

- Networks: OR logic
- Search: AND logic with keywords/autotargeting

**Yandex Audiences sources:**
- CRM data uploads (emails, phones, device IDs)
- Yandex Metrica segments
- Look-alike audiences
- Location-based segments
- DMP (data provider) segments

### 5.8 Автотаргетинг (Autotargeting)

Technology matching ads to queries without keywords. Analyzes ad text + landing page.

**Five query categories:**

| Category | Russian | Description | Can disable? |
|----------|---------|-------------|-------------|
| Target | Целевые | Ad precisely answers query | NO (mandatory) |
| Narrow | Узкие | Query is more specific than ad | Yes |
| Broad | Широкие | General query, your offer fits category | Yes |
| Alternative | Альтернативные | Substitutable product queries | Yes |
| Related | Сопутствующие | Complementary product queries | Yes |

**Brand options:**
- Your brand mentions
- Competitor brand mentions
- No brand mentions

**Rules:**
- MANDATORY for search/Maps placements (at least one category must be on)
- Networks allow complete disablement
- Search always requires "Target" category enabled

### 5.9 Ключевые фразы (Keywords)

**Matching on search:** word-for-word + semantic matching (synonyms, typos, rephrasing).
**Matching in networks:** topic/interest signals.

**Limits:**
- Max phrase length: 4,096 chars (including operators, spaces, minus-words)
- Max words per phrase: 7
- Max phrases per group: 200
- Allowed chars: Cyrillic, Latin, Turkish, Kazakh, Ukrainian, Belarusian letters; `"`, `-`, `+`, `!`, space, operators

**Stop words:** Service words (prepositions, conjunctions, articles) auto-removed during matching. Fix with `+` or `!` operators.

**Two expansion mechanisms:**
1. Autotargeting -- from ad text/landing page (controlled by categories)
2. Semantic matching -- synonyms/associations from keywords (NOT controlled by autotargeting categories)
- Only negative keywords reliably block both mechanisms

### 5.10 Операторы ключевых фраз (Keyword Operators)

| Operator | Name | Effect | Example |
|----------|------|--------|---------|
| `" "` | Quotes | Fixes word count; order free; no extra words | `"купить авто"` matches "авто купить" but NOT "купить красное авто" |
| `!` | Exclamation | Fixes word form (case, number, tense) | `!москву` only "москву", not "москва" |
| `+` | Plus | Fixes stop words (prepositions etc.) | `+на дому` keeps "на", not "по" |
| `[ ]` | Brackets | Fixes word order; extra words allowed outside | `[москва париж]` order locked |
| `( | )` | Grouping | OR for alternatives | `(пуховик|куртку)` = either variant |

Operators combine: `[дома на !воде]` fixes order AND word form.

### 5.11 Минус-фразы (Negative Keywords)

**Matching:** All words of negative phrase must be present in query. Extra query words don't prevent blocking.

**Exception:** If negative phrase exactly matches a keyword, the negative is IGNORED (keyword takes priority).

**Levels:**

| Level | Max words | Max chars |
|-------|-----------|-----------|
| Keyword level | via `-` after phrase | N/A |
| Ad group | 7 words per phrase | 4,096 chars (excl. spaces) |
| Campaign | 7 words per phrase | 20,000 chars (excl. spaces) |
| Shared sets | Reusable across campaigns | Same limits |

All levels are additive (complement, not replace).

**Supported operators in negatives:** `" "`, `[ ]`, `!`, `+`

### 5.12 Корректировки ставок (Bid Adjustments)

All adjustment types with ranges:

| Type | Range | Notes |
|------|-------|-------|
| Целевая аудитория (Target audience) | -100% to +1200% | By audience segment |
| Пол и возраст (Gender & Age) | -100% to +1200% | Demographics |
| Видео (Video) | -50% to +1200% | More restrictive minimum |
| Регион показа (Region) | -90% to +1200% | Campaign level only |
| Устройства (Devices) | -100% to +1200% | Smartphones, tablets, desktop, Connected TV |
| Погода (Weather) | -100% to +1200% | Temperature, precipitation, cloud cover |
| Эксклюзивное размещение (Exclusive placement) | 0% to +1200% | Positive only |
| Платежеспособность (Solvency) | -100% to +1200% | Top 1%, 2-5%, 6-10% |
| Уровень трат в категории (Category spending) | -100% to +1200% | E-commerce in ЕПК |
| Группа (Group-level CPC/budget) | -99% to +1200% | Multiplicative with others |

Multiple adjustments apply **sequentially** (multiplicative), NOT additively.

### 5.13 Площадки РСЯ (Network Placements)

- 50,000+ sites, apps, Connected TV apps
- Exclude up to 1,000 placements in blocklist
- Cannot exclude Yandex search properties
- Multi-stage moderation and quality monitoring for all placements

### 5.14 Офферный ретаргетинг (Offer Retargeting)

Available for product/catalog ads in ЕПК. Shows previously viewed products/catalogs in ad network.

---

## 6. Bidding Strategies

### 6.1 Performance Campaigns

| Strategy | Type | Available for | Key constraint |
|----------|------|---------------|----------------|
| Максимум кликов (Max Clicks) | Automatic | ЕПК, Search Banner | System manages bids for max clicks within budget |
| Максимум кликов с ручными ставками (Max Clicks Manual) | Manual | ЕПК (Search only) | Advertiser sets per-condition bids |
| Максимум конверсий (Max Conversions) | Automatic | ЕПК | CPA target or budget-based. Needs Metrica + goals |
| Максимум прибыли (Max Profit) | Automatic (beta) | ЕПК only | Revenue optimization |
| Оптимизация конверсий (Conversion Optimization) | Automatic | Mobile app campaigns | With tracking links |
| Оптимизация кликов (Click Optimization) | Automatic | Mobile app campaigns | Click-focused |

### 6.2 Media / Branding Campaigns

| Strategy | Pricing |
|----------|---------|
| CPM аукцион (Auction CPM) | From 5 RUB / 1000 impressions |
| Фиксированная CPM (Fixed CPM) | Guaranteed volume, premium placements |

### 6.3 Manual Strategy Details

- Min daily budget: 300 RUB
- Budget distributes across calendar week; daily overspend up to 30%
- Max 3 budget changes per 24 hours
- Decreases apply next day; increases immediate
- Time: Moscow time regardless of campaign timezone
- Previously set bids preserved when switching back from automatic

### 6.4 Maximum Conversions Details

**Payment models:**
- Pay-per-conversion: charge only for target actions
- Pay-per-click: charge per click while targeting CPA

**Requirements:**
- Yandex Metrica counter installed
- Goals configured in Metrica
- Phone verification in user settings
- Min 10 conversions/week for reliable operation
- 7--14 days learning period

**Budget constraint:** System cannot spend >35% of weekly budget daily.

---

## 7. Account & Campaign Limits

### 7.1 Structure Limits

| Entity | Limit |
|--------|-------|
| Campaigns per account | 3,000 total |
| Active campaigns | 1,000 max |
| Ad groups per campaign | 1,000 |
| Ads per group | 50 |
| Keywords per group | 200 |
| Words per keyword phrase | 7 |
| Keyword phrase length | 4,096 chars (incl. operators, spaces, minus-words) |
| Negative phrases per group | 4,096 chars (excl. spaces) |
| Negative phrases per campaign | 20,000 chars (excl. spaces) |
| Words per negative phrase | 7 |
| Sitelinks per ad | 8 |
| Callouts per ad/group/campaign | 50 |
| Callout length | 25 chars |
| Total callout length (desktop) | 132 chars |
| Total callout length (mobile) | 76 chars |
| Promotions per account | 1,000 |
| Geo addresses per group (radius) | 100 |
| Radius range | 0.5--10 km |
| Blocked placements (sites) | 1,000 |
| Blocked IPs | 25 |
| Experiments per campaign | 5 |
| Feeds per account | 50 |
| Interest conditions per group | 30 |
| iOS mobile app campaigns per app | 10 |

### 7.2 Feed Limits

| Parameter | Value |
|-----------|-------|
| Max feed size (URL) | 512 MB |
| Max feed size (upload) | 200 MB |
| Max feeds per account | 50 |
| Update frequency | Once daily (or more if possible) |
| Archive formats | ZIP, GZ |
| Feed formats | YML (via URL), CSV (URL or upload) |

### 7.3 API Limits (v5)

| Parameter | Value |
|-----------|-------|
| Concurrent requests | 5 per advertiser |
| Reports per 10 seconds | 20 requests per advertiser |
| Offline reports in queue | 5 per advertiser |
| Report retention | 5 hours |
| Error penalty | 20 points per failed call |
| Statistics history | Last 3 years |
| Query field history | Last 180 days |

Daily point allocation varies by advertiser based on campaign activity (impressions, clicks, spend). Distributed as 1/24 per hour via sliding window.

---

## 8. Conversion Tracking

### 8.1 Яндекс.Метрика Integration

- Metrica counter must be installed on the site
- Goals configured in Metrica feed into Direct strategies
- All Metrica conversion data can be exported to Direct
- Data may appear with several hours delay

### 8.2 Центр конверсий (Conversion Center)

Unified interface for:
- Online conversions (from Metrica)
- Offline conversions (from CRM)
- Call conversions (phone-based)

**Upload methods:** FTP/SFTP, HTTP/HTTPS links, Google Sheets, direct file upload.

**File format:** CSV with semicolon delimiters. Required fields: `create_date_time` + at least one identifier (ClientID, email, phone).

**Order statuses:** PAID, IN_PROGRESS, CANCELLED, SPAM (or JavaScript goal identifiers).

**Auto-created goals:** "CRM: Order Created", "CRM: Order Paid".

### 8.3 Offline Conversions

**Attribution quality tiers:**

| ClientID | Phone/Email | Quality |
|----------|-------------|---------|
| Yes | Yes | Maximum |
| Yes | No | Good |
| No | Yes | Medium (50% of max) |

**Attribution window:** 21 days for initial attribution, +90 days for status updates.

**Setup:** Collect ClientID via `getClientID` JavaScript method for maximum accuracy.

### 8.4 Call Conversions

Phone-based conversions uploaded as conversion data using phone numbers or hashed identifiers.

### 8.5 Модели атрибуции (Attribution Models)

| Model | Window | Description |
|-------|--------|-------------|
| Автоматическая (Automatic) | ML-based | Machine learning; best for strategy training |
| Первый переход (First Click) | 180 days | First site visit source |
| Последний переход (Last Click) | 180 days | Current visit source |
| Последний значимый переход (Last Significant Click) | 90 days | Last significant source (ads, search, external); ignores bookmarks/direct |
| Последний переход из Директа (Last Click from Direct) | 180 days | Isolates Direct's contribution |
| Первый показ из Директа (First Display from Direct) | 1--30 days (configurable) | First display impression; cross-device. Report Wizard only |
| Последний показ из Директа (Last Display from Direct) | 1--30 days (configurable) | Last display impression; cross-device. Report Wizard only |

---

## 9. Key Differences from Google Ads

### 9.1 Keyword Matching

| Feature | Yandex.Direct | Google Ads |
|---------|---------------|------------|
| Default matching | Word-for-word + semantic expansion | Broad match (default since 2024) |
| Exact match | `"кавычки"` (fixes word count, not order) | [square brackets] |
| Phrase match | No direct equivalent | "quotes" |
| Word order | `[квадратные скобки]` | Built into phrase match |
| Word form | `!восклицательный` | No equivalent (auto-handles) |
| Stop words | `+плюс` fixes prepositions | No equivalent needed |
| Negative match types | Operators apply to negatives too | Exact/phrase/broad negative types |
| Max words per keyword | 7 | No limit |
| Semantic expansion | Always on; only negatives block it | Controlled by match type |

### 9.2 Autotargeting vs Google Smart Bidding

Yandex autotargeting is a **separate targeting mechanism** that selects queries based on ad text and landing page, independent of keywords. Google has no direct equivalent -- closest is Performance Max or broad match + smart bidding.

### 9.3 Campaign Structure

| Feature | Yandex.Direct | Google Ads |
|---------|---------------|------------|
| Primary campaign type | ЕПК (unified) | Separate types (Search, Display, PMax, etc.) |
| Max campaigns | 3,000 (1,000 active) | 10,000 |
| Groups per campaign | 1,000 | 20,000 |
| Ads per group | 50 | 3 RSA + unlimited others |
| Keywords per group | 200 | 20,000 |

### 9.4 Network

| Feature | Yandex (РСЯ) | Google (GDN) |
|---------|--------------|--------------|
| Network size | 50,000+ sites | 2M+ sites |
| Primary market | Russia, CIS | Global |
| Site exclusion limit | 1,000 | 500 |
| Content targeting | Interests, keywords, retargeting | Topics, placements, keywords, audiences |

### 9.5 Pricing & Budget

| Feature | Yandex.Direct | Google Ads |
|---------|---------------|------------|
| Currency | RUB (primary), supports others | Local currency |
| Min daily budget (manual) | 300 RUB | No minimum |
| Daily overspend | Up to 30% | Up to 100% (2x) |
| Media pricing | CPM from 5 RUB/1000 | CPM from 0.01 USD/1000 |
| Time reference | Moscow time (always) | Account timezone |

### 9.6 Geo Targeting

| Feature | Yandex.Direct | Google Ads |
|---------|---------------|------------|
| Geo ID system | Yandex regions (UAE=210, Russia=225, World=0) | Google geo constants (UAE=2784, Russia=2643) |
| Radius targeting | 0.5--10 km, max 100 points | 1--500 miles, unlimited |
| Extended geo | Crypta-based regular location | "Presence or interest" option |
| Location source | IP + Crypta (90-day patterns) | IP + GPS + Wi-Fi + search history |

### 9.7 Extensions

| Extension | Yandex.Direct | Google Ads |
|-----------|---------------|------------|
| Sitelinks | 8, title 30 chars, desc 60 chars | 20, title 25 chars, desc 35 chars |
| Callouts | 50 per level, 25 chars each | 20, 25 chars each |
| Structured snippets | Not available (use callouts) | Available (header + values) |
| Promotion | 6 types, 45 chars | Occasion-based, amounts/codes |
| Price | In-ad price field | Price extensions with tiers |
| vCard | Built-in with business info | Location extensions (Google Business) |
| Call | Via vCard/organization | Dedicated call extension |
| Image | In-ad images/carousel | Image extensions |

### 9.8 Display Link

| Feature | Yandex.Direct | Google Ads |
|---------|---------------|------------|
| Character limit | 20 chars | 2 x 15 chars (path 1 + path 2) |
| Default if empty | Ad headline | Domain only |

---

## 10. Campaign Settings Reference

### 10.1 Campaign-Level Settings

- Landing page URL (with auto-linked Metrica + organization)
- Placement selection (Search, РСЯ, Maps, Telegram)
- Bidding strategy
- Show schedule (time targeting)
- Campaign start/end dates
- Organization contact info (Yandex Business)
- URL parameters (UTM + dynamic params)
- Promotional offer
- Impression frequency cap (up to 30 days)
- Brand Lift (display only)
- Auto-apply recommendations
- Bid adjustments (audience, gender/age, video, region, devices, weather, solvency, exclusive placement)
- Negative keywords
- Ad prioritization
- Extended geo targeting toggle
- Experiments (up to 5)
- Site monitoring (auto-pause if unavailable)
- Email/SMS notifications
- Blocked sites/apps (up to 1,000)
- IP blocking (up to 25)
- Video placement exclusion (display only)

### 10.2 Dynamic URL Parameters (Yandex)

```
utm_source=yandex
utm_medium=cpc
utm_campaign={campaign_id}
utm_content={ad_id}
utm_term={keyword}
device={device_type}
region={region_id}
position={position_type}
```

### 10.3 Key Region IDs (Yandex)

| Region | ID |
|--------|----|
| Весь мир (World) | 0 |
| Россия (Russia) | 225 |
| ОАЭ (UAE) | 210 |
| Украина (Ukraine) | 187 |
| Казахстан (Kazakhstan) | 159 |
| Москва (Moscow) | 1 |
| Санкт-Петербург | 2 |

---

## 11. Feeds

### 11.1 Supported Formats

- YML (Yandex Market Language) -- via URL
- CSV -- via URL or direct upload
- Google Merchant format (via YML conversion)

### 11.2 Specifications

| Parameter | Value |
|-----------|-------|
| Max feed size (URL) | 512 MB |
| Max feed size (upload) | 200 MB |
| Max feeds per account | 50 |
| Update frequency | Once daily minimum |
| Archive | ZIP or GZ |
| Auth | HTTP/HTTPS with optional login |

### 11.3 Feed Usage

- ЕПК: product ads, catalog page ads
- Товарная кампания: product + catalog + store ads
- Смарт-баннеры (legacy): dynamic product banners
- Динамические объявления (legacy): auto-generated text ads

---

## 12. Moderation

- All ads require moderation before launch
- Typical turnaround: several hours on weekdays
- Non-compliant sitelinks/callouts cause ads to show without them
- Display links rejected by moderator are not shown
- Each carousel slide moderated separately
- Promotions require text + link moderation

---

## 13. API v5 Quick Reference

### 13.1 Points System

- Daily limit: individual per advertiser, based on activity
- Hourly: 1/24 of daily + unused from previous 23 hours
- Max concurrent requests: 5
- Error penalty: 20 points
- Reports: max 20 requests per 10 seconds, max 5 queued offline reports

### 13.2 Key API Services

| Service | Methods |
|---------|---------|
| Campaigns | Get, Add, Update, Delete, Suspend, Resume, Archive, Unarchive |
| AdGroups | Get, Add, Update, Delete |
| Ads | Get, Add, Update, Delete, Moderate, Suspend, Resume |
| Keywords | Get, Add, Update, Delete |
| KeywordBids | Get, Set |
| Sitelinks | Get, Add, Delete |
| AdExtensions | Get (callouts, etc.) |
| Dictionaries | Get (regions, currencies, etc.) |
| Reports | Custom reports (offline, API v5) |
| Changes | Check for account changes |

### 13.3 Legacy API v4

- Wordstat: CreateNewWordstatReport > poll > GetWordstatReport > DeleteWordstatReport
- v4 URL: `https://api.direct.yandex.com/v4/json/`
- Sandbox: `https://api-sandbox.direct.yandex.com/v4/json/`
