# MedAtlas 3D — User Flows (MVP)

_Versiya 0.1 · 2026-12-09_

## 1. Sayt xaritasi

```mermaid
flowchart TD
    L["/ Landing"] --> D["/demo"]
    L --> REG["/register"]
    L --> LOG["/login"]
    LOG --> FP["/forgot-password"] --> RP["/reset-password"]
    REG --> APP
    LOG --> APP["/app — Dashboard"]
    APP --> EX["/app/explorer/:model"]
    APP --> QL["/app/quiz — testlar ro'yxati"]
    QL --> QA["/app/quiz/:attemptId"] --> QR["/app/quiz/:attemptId/result"]
    APP --> ST["/app/settings"]
    EX -. "AI panel (ichki)" .- EX
    APP --> ADM["/admin (reviewer/admin)"]
    ADM --> A1["/admin/structures"]
    ADM --> A2["/admin/review — tekshiruv navbati"]
    ADM --> A3["/admin/questions"]
    ADM --> A4["/admin/models"]
    ADM --> A5["/admin/knowledge"]
    ADM --> A6["/admin/users"]
    ADM --> A7["/admin/audit"]
    ADM --> A8["/admin/feedback"]
    L --> F["/attributions · /privacy · /terms"]
```

## 2. Onboarding: mehmon → faol talaba

```mermaid
flowchart TD
    A[Landing] --> B{Demo'ni sinab ko'radimi?}
    B -- Ha --> C["/demo: yuqori muchalar modeli"]
    C --> D[Suyakni tanlaydi, ma'lumot o'qiydi]
    D --> E[AI yoki test tugmasini bosadi]
    E --> F[Ro'yxatdan o'tish taklifi]
    B -- Yo'q --> F
    F --> G["/register: ism, email, parol, til, rozilik"]
    G --> H{Validatsiya}
    H -- Xato --> G
    H -- OK --> I[Hisob yaratiladi + tasdiqlash xati]
    I --> J["/app: birinchi kirish — qisqa tur (3 qadam)"]
    J --> K[Explorer'ni ochadi]
    K --> L[Emailni tasdiqlaydi → AI ochiladi]
```

**Birinchi kirish turi (3 qadam):** (1) modelni aylantirish va tanlash, (2) qidiruv `Ctrl+K`, (3) AI panel va test. "O'tkazib yuborish" tugmasi bor; holat foydalanuvchi sozlamalarida saqlanadi.

## 3. Explorer: o'rganish sikli

```mermaid
sequenceDiagram
    actor S as Talaba
    participant UI as Explorer UI
    participant API as API
    participant CDN as Object storage

    S->>UI: /app/explorer/upper_limb ochadi
    UI->>API: GET /models/upper_limb
    API-->>UI: file_url, lod, mesh_map
    UI->>CDN: GET lod1.glb (tez preview)
    UI->>CDN: GET lod0.glb (fonda)
    S->>UI: Suyakni bosadi (raycast)
    UI->>UI: highlight + URL ?s=...
    UI->>API: GET /structures/{id}?locale=uz
    API-->>UI: nomlar, matnlar, bog'liqliklar, manbalar
    UI->>API: POST /progress/views (debounce 3 s)
    S->>UI: "AI'dan so'rash"
    UI->>UI: AI panel ochiladi (structure_id konteksti bilan)
```

## 4. Qidiruv

```mermaid
flowchart LR
    A["Ctrl+K yoki /"] --> B[Qidiruv oynasi]
    B --> C[Matn kiritadi]
    C -->|"debounce 200 ms"| D["GET /search?q=..."]
    D --> E{Natija bormi?}
    E -- Yo'q --> F["'Topilmadi' + AI'dan so'rash taklifi"]
    E -- Ha --> G[Ro'yxat: nom, lotincha, tomoni, mos kelgan til]
    G --> H[Tanlaydi]
    H --> I{Obyekt shu modeldami?}
    I -- Ha --> J[Kamera uchadi + tanlanadi]
    I -- Yo'q --> K[Tegishli model ochiladi → keyin tanlanadi]
```

## 5. AI Tutor

```mermaid
flowchart TD
    A[Savol yuboradi] --> B{Email tasdiqlanganmi?}
    B -- Yo'q --> B1[Tasdiqlash taklifi]
    B -- Ha --> C{Kunlik limit qoldimi?}
    C -- Yo'q --> C1[Limit xabari + tiklanish vaqti]
    C -- Ha --> D[Mavzu klassifikatsiyasi]
    D -->|clinical / off_topic| D1[Shablon rad javobi + izoh]
    D -->|anatomy / translation / quiz| E[Gibrid qidiruv]
    E --> F{Yetarli kontekst bormi?}
    F -- Yo'q --> F1["'Tekshirilgan ma'lumot yo'q' javobi"]
    F -- Ha --> G[LLM streaming javob]
    G --> H[Iqtiboslar tekshiruvi]
    H --> I[Javob + manbalar]
    I --> J[👍 / 👎 / Xato bor]
```

## 6. Test topshirish

```mermaid
sequenceDiagram
    actor S as Talaba
    participant UI
    participant API

    S->>UI: Mavzuni tanlaydi ("Kaft usti suyaklari")
    UI->>API: POST /quiz/attempts {quiz_id}
    API-->>UI: attempt_id, deadline_at, savollar (javoblarsiz)
    loop Har bir savol
        S->>UI: Javob beradi (variant / 3D'da bosish / moslashtirish)
        UI->>API: PUT /quiz/attempts/{id}/answers/{qid}
    end
    alt Talaba topshiradi
        S->>UI: "Yakunlash"
    else Vaqt tugadi
        UI->>UI: avtomatik topshirish
    end
    UI->>API: POST /quiz/attempts/{id}/submit
    API->>API: ball hisoblash + progress yangilash
    API-->>UI: natija + har bir savol tahlili
    UI->>S: Natija sahifasi (3D'da to'g'ri javob ko'rsatiladi)
```

**Chekka holatlar:** sahifa yangilansa — `GET /quiz/attempts/{id}` orqali davom etadi; internet uzilsa — javoblar lokal navbatda saqlanadi va qayta ulanganda yuboriladi; vaqt tugagandan keyin kelgan javoblar rad etiladi.

## 7. Kontent tekshiruvi (admin → reviewer)

```mermaid
sequenceDiagram
    actor A as Admin (muallif)
    actor R as Reviewer (ekspert)
    participant API
    participant KB as Bilimlar bazasi

    A->>API: Tarjimani tahrirlaydi (draft)
    A->>API: POST .../submit → in_review
    API-->>R: Tekshiruv navbatida ko'rinadi
    alt Tasdiqlash
        R->>API: POST .../approve
        API->>KB: Qayta indekslash vazifasi
        API->>API: audit_logs
    else O'zgartirish so'rash
        R->>API: POST .../request-changes {comment}
        API-->>A: changes_requested + izoh
    end
```

## 8. Hisobni o'chirish

```mermaid
flowchart LR
    A[Sozlamalar → Hisobni o'chirish] --> B[Ogohlantirish: nima o'chiriladi]
    B --> C[Parolni kiritadi]
    C --> D["DELETE /me"]
    D --> E[Ism/email anonimlashtiriladi, sessiyalar bekor qilinadi]
    E --> F[30 kundan keyin to'liq o'chirish vazifasi]
    F --> G[Landing + tasdiq xabari]
```
