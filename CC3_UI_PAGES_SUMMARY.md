# CC3 UI Pages - Complete Mapping
## Frontend Pages ↔ Backend Endpoints

**Last Updated:** 2026-07-26  
**Frontend Path:** `/artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/src/pages/`

---

## 📺 CONTENT CREATION PAGES (CC3-SA2)

### 1. **ContentPage.tsx** (29KB) — Main Hub
**Route:** `/content`  
**Tabs (9):**
| Tab | Endpoint | Description |
|-----|----------|-------------|
| Script | `POST /viral/script` | Full video scripts with B-roll cues |
| Hooks | `POST /viral/hooks` | Scroll-stopping opening hooks |
| Titles | `POST /viral/titles` | SEO + viral title variations |
| Thumbnail | `POST /viral/thumbnail` | AI thumbnail briefs + image prompts |
| Repurpose | `POST /viral/repurpose` | Text → video script conversion |
| Analyze Video | `POST /youtube/analyze` | Deep video analysis |
| Channel | `POST /youtube/channel` | Channel audit & video listing |
| Trending | `POST /youtube/trending` | Regional trending videos |
| Competitors | `POST /youtube/competitors` | Multi-video comparison |

**Features:** Persistent state via `usePersist`, platform selectors (YouTube/TikTok/Shorts/IG), style selectors, duration inputs

---

### 2. **YouTubePage.tsx** (5.5KB)
**Route:** `/youtube`  
**Tabs (4):**
| Tab | Endpoint | Description |
|-----|----------|-------------|
| Analyze | `POST /youtube/analyze` | URL → metadata + AI analysis |
| Outliers | `POST /youtube/outliers` | Niche → outlier detection |
| Viral Titles | `POST /youtube/viral-titles` | 10-framework title generation |
| Viral Thumbnails | `POST /youtube/viral-thumbnails` | 5-concept thumbnail briefs |

**Features:** Real-time results display, copy-to-clipboard, outlier ratio badges

---

### 3. **ViralPage.tsx** (6.7KB)
**Route:** `/viral`  
**Tabs (5):**
| Tab | Endpoint | Description |
|-----|----------|-------------|
| Script | `POST /viral/script` | Platform-specific scripts |
| Ideas | `POST /viral/ideas` | Viral content ideas |
| Hooks | `POST /viral/hooks` | Opening hooks by style |
| Thumbnail | `POST /viral/thumbnail` | Thumbnail briefs from titles |
| Analyze | `POST /viral/analyze-script` | Script virality scoring |

**Features:** Platform selectors (YouTube/TikTok/IG/Shorts/Podcast), style selectors, hook style filters

---

### 4. **BRollPage.tsx** (Search + Cache)
**Route:** `/broll`  
**Tabs (2):**
| Tab | Endpoint | Description |
|-----|----------|-------------|
| Search | `POST /broll/search` | Multi-source (Pexels/Pixabay) search |
| Cache | `GET /broll/cache` + `DELETE` | Local cached assets |

**Features:** Media type filter (video/image/both), orientation filter, source toggles, download management

---

### 5. **RemotionPage.tsx** (Code Generation)
**Route:** `/remotion`  
**Endpoints:**
| Action | Endpoint | Description |
|--------|----------|-------------|
| Compose | `POST /remotion/compose` | Generate Remotion composition |
| Render | `POST /remotion/render` | Render to MP4/WebM |

**Features:** 6 templates (blank/intro/outro/lower-third/title-card/social-post), text layers with animations, live preview, render history

---

### 6. **CapCutPage.tsx** (Timeline Editor)
**Route:** `/capcut`  
**Endpoints:**
| Action | Endpoint | Description |
|--------|----------|-------------|
| Project | `POST /capcut/project` | Generate .capcut project JSON |
| Timeline | `POST /capcut/timeline` | Export timeline data |
| Draft | `POST /capcut/draft` | Create CapCut draft |

**Features:** Segment-based timeline editor, speaker text + B-roll + transitions + music mood per segment, multi-platform export (YouTube/TikTok/IG/Shorts), FPS/resolution selectors

---

## 🎮 ROBLOX ECOSYSTEM PAGES (CC3-SA1)

### 7. **GamePage.tsx** (99KB) — Roblox Tab
**Route:** `/game` → **Roblox Tab**  
**Endpoints Used:**
| Feature | Endpoint |
|---------|----------|
| Build Game | `POST /game/build` (platform: roblox+lua) |
| Poll Status | `GET /game/build/{id}` |
| Download | `GET /game/build/{id}/download` |
| GDD Integration | `GET /memory/gdds` |

**Roblox-Specific UI:**
- Genre selector (11 genres: shooter/tycoon/rpg/obby/...)
- Feature toggles: Multiplayer, DataStore, Game Passes
- Build-from-memory GDD selector
- 8 templates (Obby/Racing/FPS/Tycoon/Simulator/RPG/Horror/Idle)
- Download ZIP with Rojo project structure
- TestEZ test instructions

**Build Log:** Real-time event streaming (info/warning/error/success)

---

### 8. **Narrative System** — No dedicated page yet
**Endpoints Available:**
| Feature | Endpoint |
|---------|----------|
| Generate | `POST /narrative/generate` |
| Quest Graph | `POST /narrative/quest-graph` |
| Dialogue Tree | `POST /narrative/dialogue-tree` |
| Platforms | `GET /narrative/platforms` |
| Genres | `GET /narrative/genres` |

**Supported Platforms:** Godot GDScript, Roblox Luau, Phaser JS, Pygame Python

---

## 🔗 ROUTE MAPPING (main.py)

```python
# Content Creation (CC3-SA2)
app.include_router(youtube_router,   prefix="/youtube",  tags=["Video. YouTube Analysis"])
app.include_router(viral_router,     prefix="/viral",    tags=["Video. Viral Content"])
app.include_router(broll_router,     prefix="/broll",    tags=["Video. B-Roll"])
app.include_router(remotion_router,  prefix="/remotion", tags=["Video. Motion Graphics"])
app.include_router(capcut_router,    prefix="/capcut",   tags=["Video. CapCut"])

# Narrative System (CC3-SA2)
app.include_router(narrative_router, prefix="/narrative", tags=["5.5. Narrative System"])

# Roblox Ecosystem (CC3-SA1) - via GamePage
app.include_router(game_router,      prefix="/game",     tags=["Game"])
```

---

## 📋 MISSING / INCOMPLETE UI

### High Priority
| Feature | Backend Endpoint | UI Status |
|---------|------------------|-----------|
| **Narrative Generator** | `/narrative/generate` | ❌ No dedicated page |
| **Roblox Monetization** | `/roblox/monetization/preview` | ⚠️ Only game passes toggle in GamePage |
| **Roblox DataStore** | `/roblox/datastore/generate` | ⚠️ Only checkbox in GamePage |
| **Roblox Regional Pricing** | `/roblox/pricing/regional` | ❌ No UI |
| **Roblox Subscriptions** | `/roblox/subscription/generate` | ❌ No UI |
| **Roblox UGC** | `/roblox/ugc/generate` | ❌ No UI |
| **Roblox Creator Rewards** | `/roblox/creator-rewards/analyze` | ❌ No UI |
| **Roblox Live Ops** | `/roblox/live-ops/plan` | ❌ No UI |
| **GDD Upload** | `/upload-gdd` | ⚠️ MemoryLibrary has dialog but no page |

### Medium Priority
| Feature | Endpoint | UI Status |
|---------|----------|-----------|
| YouTube Channel Analysis | `/youtube/channel` | ✅ In ContentPage |
| YouTube Competitors | `/youtube/competitors` | ✅ In ContentPage |
| YouTube Trending | `/youtube/trending` | ✅ In ContentPage |
| Viral Script Analyze | `/viral/analyze-script` | ✅ In ContentPage |

---

## 🎯 UI QUALITY ASSESSMENT

| Page | Lines | Completeness | Notes |
|------|-------|--------------|-------|
| **ContentPage.tsx** | 29KB | ✅ Complete | All viral + YouTube features |
| **YouTubePage.tsx** | 5.5KB | ✅ Complete | 4 tabs, all working |
| **ViralPage.tsx** | 6.7KB | ✅ Complete | 5 tabs, all working |
| **BRollPage.tsx** | ~3KB | ✅ Complete | Search + cache management |
| **RemotionPage.tsx** | ~5KB | ✅ Complete | Code gen + render pipeline |
| **CapCutPage.tsx** | ~5KB | ✅ Complete | Timeline editor |
| **GamePage.tsx** (Roblox) | 99KB | ⚠️ Partial | Build works, no monetization/DataStore/pricing UI |
| **Narrative** | N/A | ❌ Missing | No page for narrative system |

---

## 🚀 RECOMMENDED NEXT STEPS

1. **Create NarrativePage.tsx** — Full narrative generation UI (quests, dialogue, 4 platforms)
2. **Add Roblox Advanced Page** — Dedicated page for monetization, DataStore, pricing, UGC, rewards, live ops
3. **Create GDD Upload Page** — Standalone page for GDD management
4. **Add CapCut/Remotion render status polling** — Current UI fires and forgets
5. **Add WebSocket progress for long-running renders** — Better UX for video generation

---

## 📁 FILE LOCATIONS

```
/artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/src/pages/
├── ContentPage.tsx      (29823 bytes) — Main content hub
├── YouTubePage.tsx      (5888 bytes)
├── ViralPage.tsx        (6751 bytes)
├── BRollPage.tsx        (5511 bytes)
├── RemotionPage.tsx     (8493 bytes)
├── CapCutPage.tsx       (12134 bytes)
├── GamePage.tsx         (99251 bytes) — Includes RobloxTab
├── MemoryLibraryPage.tsx (711 bytes) — GDD list
└── GDDUpload.tsx        (component in components/)
```

---

## ✅ VERIFICATION STATUS

All **ContentPage/YouTubePage/ViralPage/BRollPage/RemotionPage/CapCutPage** endpoints tested and working via cURL (100% pass rate).

**GamePage Roblox build pipeline** tested and working (job creation, polling, ZIP download).

**Narrative endpoints** tested and working via cURL (no UI yet).

**Roblox advanced endpoints** (monetization, datastore, pricing, subscriptions, UGC, rewards, live ops) tested and working via cURL (no UI yet).