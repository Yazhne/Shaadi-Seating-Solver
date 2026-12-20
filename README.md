<div align="center">

# 💍 Shaadi Seating Solver

**400 guests. 40 tables. Two feuding uncles. One button.**

A wedding seating planner that keeps grandparents out of the draught, leaves room for wheelchairs, and re-seats last-minute RSVPs with *the fewest possible moves*.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-4.2%2B-092E20?logo=django&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D%20view-000000?logo=three.js&logoColor=white)
![Tests](https://img.shields.io/badge/tests-12%20passing-brightgreen)
![AWS Ready](https://img.shields.io/badge/AWS-Lambda%20%7C%20Step%20Functions%20%7C%20Amplify-FF9900?logo=amazonaws&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)

*Built for the AWS Winter Internship challenge*

</div>

---

## 🧠 The problem (caveman version)
Big wedding. Many families. Many tables. Humans do the seating by hand, so aunties fight, Grandma ends up in the cold wind, and the wheelchair can't get through. Everyone wants the same warm tables, and then a family RSVPs at the last minute.

**Our fix:** a website that does the seating, and re-does it smartly when plans change.

## ✨ Features
| | |
|---|---|
| 📝 **Booking page** | Families RSVP with each guest's age group, grandparent, wheelchair and "keep away from X". Late RSVPs are flagged automatically. |
| 🗺️ **Admin dashboard** | Live seating map, stats, warnings, table setup, constraint rules. |
| ▶️ **One-click solver** | Greedy placement + local-search optimisation. 400 guests in under a second. |
| ⏰ **Late-RSVP mode** | Seats newcomers while **existing guests don't move**. Reshuffles only if truly stuck. |
| 🖱️ **Drag & drop + 🔒 lock** | Move guests by hand and pin them so the solver never touches them. |
| 🎥 **3D drone view** | Three.js hall that orbits over live data. Great for demos. |
| 🧪 **Tested solver** | 12 unit tests covering every hard and soft rule. |

## 📸 Screenshots
| Booking | Admin map | 3D view |
|---|---|---|
| ![booking](docs/screenshots/booking.png) | ![admin](docs/screenshots/admin.png) | ![3d](docs/screenshots/3d.png) |

## 🧩 How the solver thinks
**Hard rules (never broken)**
- A table never overflows.
- "Keep apart" pairs never share a table.
- Wheelchair guests go only to accessible tables, and each counts as **2 seats**.

**Soft rules (scored)**
- Families sit together (+2 per pair).
- Grandparents avoid draughty tables (−10).
- Warm tables go to elders first, then early RSVPs.
- "Sit together" requests are honoured (+5).

**Algorithm**
1. **Greedy:** order parties by elders → early RSVP, then put each guest on the best-scoring valid table.
2. **Local search:** swap random pairs of guests and keep a swap only if the total score improves and every hard rule still holds.
3. **Late RSVP:** lock everyone already seated, place only the new guests, and fall back to a full reshuffle (keeping manual pins) only if someone can't fit.

## 🏗️ Architecture
```mermaid
flowchart LR
  B[Booking page] -->|POST /api/rsvp| API
  A[Admin page] -->|solve / swap / tables| API
  V[3D view] -->|GET /api/assignments| API
  API[Django JSON API] -->|plain dicts| S[solver/engine.py<br/>pure Python]
  API --> DB[(SQLite)]
```
```
shaadi_seating/
├── config/        # settings, urls
├── core/          # models, JSON API views, seed command
├── solver/        # pure Python (no Django imports) + tests
└── templates/     # booking.html, admin.html, view3d.html
```

## 🚀 Quick start
```bash
git clone https://github.com/Swetasv-19/shaadi-seating-solver.git
cd shaadi-seating-solver
pip install -r requirements.txt
python manage.py migrate
python manage.py seed          # 40 tables, ~400 guests, two feuding uncles
python manage.py runserver
```
| Page | URL |
|---|---|
| Booking | http://127.0.0.1:8000/ |
| Admin | http://127.0.0.1:8000/admin-panel/ |
| 3D view | http://127.0.0.1:8000/3d/ |

**60-second demo:** open Admin → **Run Solver** → submit a late wheelchair family on the booking page → **Re-seat late RSVPs** → watch *Moves: 0* and the new orange dots in 3D.

## 🔌 API
| Method | Endpoint | What it does |
|---|---|---|
| POST | `/api/rsvp/` | Submit a family RSVP (`is_late` supported) |
| GET | `/api/party/<id>/` | Table assignment for a family |
| GET / POST | `/api/tables/` | List or add tables |
| GET / POST | `/api/constraints/` | List or add separate/together rules |
| GET | `/api/assignments/` | Full seating state, stats, unseated guests |
| POST | `/api/solve/` | `{"mode": "full"}` or `{"mode": "late"}` |
| POST | `/api/assignments/swap/` | Move or lock one guest |

## 🧪 Tests
```bash
python -m unittest solver.tests -v
```

## ☁️ AWS roadmap
The solver is plain Python with dict in, dict out, so it moves to the cloud without a rewrite.
- **AWS Lambda:** wrap `solver.engine.solve` / `resolve` as the compute function.
- **AWS Step Functions:** orchestrate *validate → solve → score check → notify*.
- **AWS Amplify:** host the booking, admin and 3D frontends.

## 👥 Team
| Role | Who |
|---|---|
| Web and solver | Sweta, `<teammate>` |
| Cloud and hosting | `<teammate>`, `<teammate>` |

## 📄 License
MIT. See [LICENSE](LICENSE).
