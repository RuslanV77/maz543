import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import math

st.set_page_config(page_title="МАЗ-543 (8×8 / 8×4)", layout="wide")

M_DV, I_PP, I_GL, I_KOL, ETA_TR, R_K, BASE_FUEL, G = 2412.153, 0.831, 1.92, 5.1, 0.815, 0.75, 115.0, 9.81

KPP_GEARS = {
    "I передача (i = 3.2)": 3.2,
    "II передача (i = 1.8)": 1.8,
    "III передача (i = 1.0)": 1.0,
    "Задний ход (i = 1.5)": 1.5
}
RK_MODES = {
    "Повышенный ряд (i = 1.0)": 1.0,
    "Пониженный ряд (i = 1.88)": 1.88
}

ROAD_PRESETS = {
    "Сухой асфальт / твердое покрытие": {
        "phi": 0.75, "kpp": "III передача (i = 1.0)", "rk": "Повышенный ряд (i = 1.0)",
        "is_8x8": False, "road_color": "#4b5263", "sky_color": "#e8f1f8",
        "advice": "Оптимально: формула 8×4, III передача, повышенный ряд. Экономия топлива до 12–15%."
    },
    "Мокрый скользкий асфальт (дождь)": {
        "phi": 0.45, "kpp": "II передача (i = 1.8)", "rk": "Повышенный ряд (i = 1.0)",
        "is_8x8": False, "road_color": "#2c3e50", "sky_color": "#cfd8dc",
        "advice": "Оптимально: 8×4 или частичное подключение, II передача, плавная подача топлива."
    },
    "Гололёд / укатанный снег": {
        "phi": 0.18, "kpp": "II передача (i = 1.8)", "rk": "Повышенный ряд (i = 1.0)",
        "is_8x8": False, "road_color": "#81d4fa", "sky_color": "#e1f5fe",
        "advice": "ВНИМАНИЕ! Отключить крайние мосты (8×4) для защиты от бокового сноса (эффект Жуковского)."
    },
    "Тяжелое бездорожье (грязь, глубокий снег)": {
        "phi": 0.30, "kpp": "I передача (i = 3.2)", "rk": "Пониженный ряд (i = 1.88)",
        "is_8x8": True, "road_color": "#5d4037", "sky_color": "#efebe9",
        "advice": "Оптимально: включить электромуфты (8×8), пониженный ряд РК и I передачу (до 118,1 кН·м)!"
    }
}

st.title("🚛 Моделирование трансмиссии шасси МАЗ-543 (8×8 / 8×4)")
st.caption("Алгоритм управления с электромагнитными фрикционными муфтами | Автор модели: Васюков Р.Р.")

with st.sidebar:
    st.header("⚙️ Параметры управления")
    road_name = st.selectbox("1. Дорожные и погодные условия:", list(ROAD_PRESETS.keys()))
    preset = ROAD_PRESETS[road_name]
    use_auto = st.checkbox("Автоматический выбор режима (Таблица 1)", value=True)
    if use_auto:
        kpp_name, rk_name, is_8x8 = preset["kpp"], preset["rk"], preset["is_8x8"]
        st.info(f"Авторежим: **{kpp_name}**, **{rk_name}**, схема **{'8×8 (8 колес)' if is_8x8 else '8×4 (4 колеса)'}**")
    else:
        kpp_name = st.selectbox("2. Передача ГМП / КПП:", list(KPP_GEARS.keys()), index=list(KPP_GEARS.keys()).index(preset["kpp"]))
        rk_name = st.selectbox("3. Режим раздаточной коробки:", list(RK_MODES.keys()), index=list(RK_MODES.keys()).index(preset["rk"]))
        is_8x8 = st.radio("4. Электромуфты (поз. 10):", (False, True), index=1 if preset["is_8x8"] else 0, format_func=lambda x: "Включены (8×8 — 8 колес)" if x else "Отключены (8×4 — 4 колеса)")
    mass_t = st.slider("5. Полная масса шасси (тонн):", 25.0, 45.0, 40.0, 0.5)
    slope_deg = st.slider("6. Угол подъема местности (°):", 0, 30, 0, 1)

phi, i_kp, i_rk = preset["phi"], KPP_GEARS[kpp_name], RK_MODES[rk_name]
mass_kg, alpha_rad = mass_t * 1000.0, math.radians(slope_deg)
m_k = M_DV * I_PP * i_kp * i_rk * I_GL * I_KOL * ETA_TR
f_t = m_k / R_K
g_sc = mass_kg * G * math.cos(alpha_rad) * (1.0 if is_8x8 else 0.5)
f_max, f_slope = phi * g_sc, mass_kg * G * math.sin(alpha_rad)
fuel = BASE_FUEL * (1.0 if is_8x8 else 0.865) * (1.25 if i_rk > 1.0 else 1.0)
is_slipping = f_t > f_max
is_stalling = (not is_slipping) and (f_t < f_slope)
is_reverse = "Задний" in kpp_name

c1, c2, c3, c4 = st.columns(4)
c1.metric("Крутящий момент (Mк)", f"{m_k/1000:.1f} кН·м", f"{m_k:,.0f} Н·м")
c2.metric("Сила тяги (Fт)", f"{f_t/1000:.1f} кН", f"Подъем: {f_slope/1000:.1f} кН")
c3.metric("Предел сцепления (φ·Gсц)", f"{f_max/1000:.1f} кН", f"φ = {phi}")
c4.metric("Расход топлива", f"{fuel:.1f} л/100 км", "-13.5% (8×4)" if not is_8x8 else "Полный привод 8×8")

if is_slipping:
    st.error(f"🚨 РИСК БУКСОВАНИЯ И СНОСА! Сила тяги ({f_t/1000:.1f} кН) > сцепления ({f_max/1000:.1f} кН).")
elif is_stalling:
    st.warning(f"⚠️ НЕ ХВАТАЕТ ТЯГИ ДЛЯ ПОДЪЕМА! Сила тяги ({f_t/1000:.1f} кН) < сопротивления ({f_slope/1000:.1f} кН).")
else:
    st.success(f"✅ ДВИЖЕНИЕ УСТОЙЧИВОЕ (Fт ≤ φ·Gсц): {f_t/1000:.1f} кН ≤ {f_max/1000:.1f} кН.")

speed_factor = round(2.8 / (i_kp * i_rk), 2)
mode_lbl = f"Схема: {'8×8 (8 ведущих колес)' if is_8x8 else '8×4 (4 средних колеса)'} | {kpp_name}"

js_lines = [
    f'<div style="border-radius:10px;overflow:hidden;border:1px solid #3e4451;background:{preset["sky_color"]};">',
    '<canvas id="sim" width="960" height="240" style="width:100%;height:240px;display:block;"></canvas></div>',
    '<script>',
    'const c = document.getElementById("sim"), ctx = c.getContext("2d");',
    f'const is8 = {"true" if is_8x8 else "false"}, slip = {"true" if is_slipping else "false"}, stall = {"true" if is_stalling else "false"}, rev = {"true" if is_reverse else "false"};',
    f'const slope = {slope_deg}, spd = {speed_factor}, rCol = "{preset["road_color"]}", lbl = "{mode_lbl}";',
    'let tx = 80, wa = 0, ro = 0, tread = 0;',
    'function sideWheel(x, y, r, a, drv, sl) {',
    '  ctx.save(); ctx.translate(x, y);',
    '  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fillStyle = "#1c1e24"; ctx.fill();',
    '  ctx.lineWidth = 3; ctx.strokeStyle = (sl && drv) ? "#ff3b30" : (drv ? "#34c759" : "#8e8e93"); ctx.stroke();',
    '  ctx.rotate(a); ctx.beginPath(); ctx.arc(0, 0, r * 0.48, 0, Math.PI * 2); ctx.fillStyle = drv ? "#2e7d32" : "#5c6370"; ctx.fill();',
    '  ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-r*0.45,0); ctx.lineTo(r*0.45,0); ctx.moveTo(0,-r*0.45); ctx.lineTo(0,r*0.45); ctx.stroke();',
    '  ctx.restore();',
    '  if (sl && drv) { ctx.fillStyle = "rgba(255,59,48,0.8)"; for (let i=0; i<3; i++) ctx.fillRect(x-12-Math.random()*22, y+r-2-Math.random()*12, 4, 4); }',
    '}',
    'function sideTruck(x, y) {',
    '  ctx.save(); ctx.translate(x, y);',
    '  ctx.fillStyle = "#2b3326"; ctx.fillRect(10, -42, 240, 14);',
    '  ctx.fillStyle = "#3d4a35"; ctx.fillRect(70, -74, 112, 34);',
    '  ctx.fillStyle = "#4b5b42"; ctx.fillRect(178, -78, 68, 38);',
    '  ctx.fillStyle = "#81d4fa"; ctx.fillRect(226, -72, 15, 16);',
    '  ctx.fillStyle = "#36422f"; ctx.fillRect(12, -82, 160, 40);',
    '  const ax = new Array(35, 85, 175, 225);',
    '  ax.forEach((p, i) => { const d = is8 || (i===1 || i===2); ctx.fillStyle = d ? "#34c759" : "#8e8e93"; ctx.fillRect(p-6, -32, 12, 10); sideWheel(p, -18, 17, wa, d, slip); });',
    '  ctx.restore();',
    '}',
    'function topView8x8() {',
    '  ctx.save(); ctx.fillStyle = "#181a1f"; ctx.fillRect(590, 0, 370, 240);',
    '  ctx.strokeStyle = "#3e4451"; ctx.lineWidth = 2; ctx.strokeRect(590, 0, 370, 240);',
    '  ctx.fillStyle = "#61afef"; ctx.font = "bold 12px sans-serif"; ctx.fillText("ВИД СВЕРХУ: ТРАНСМИССИЯ 8×8 (8 КОЛЕС)", 615, 24);',
    '  const cx = 775;',
    '  ctx.fillStyle = "#3e4451"; ctx.fillRect(cx-24, 42, 6, 175); ctx.fillRect(cx+18, 42, 6, 175);',
    '  ctx.fillStyle = "#34c759"; ctx.fillRect(cx-3, 85, 6, 85);',
    '  ctx.fillStyle = is8 ? "#34c759" : "#5c6370"; ctx.fillRect(cx-3, 55, 6, 30); ctx.fillRect(cx-3, 170, 6, 35);',
    '  ctx.fillStyle = is8 ? "#34c759" : "#ff9500"; ctx.fillRect(cx-10, 76, 20, 12); ctx.fillRect(cx-10, 168, 20, 12);',
    '  ctx.fillStyle = "#fff"; ctx.font = "bold 9px sans-serif"; ctx.fillText("Муфта 10", cx+15, 85); ctx.fillText("Муфта 10", cx+15, 177);',
    '  const ys = new Array(55, 100, 155, 200); const names = new Array("I ось", "II ось", "III ось", "IV ось");',
    '  ys.forEach((y, idx) => {',
    '    const drv = is8 || (idx === 1 || idx === 2);',
    '    const col = (slip && drv) ? "#ff3b30" : (drv ? "#34c759" : "#6c757d");',
    '    ctx.fillStyle = col; ctx.fillRect(cx-58, y-3, 116, 6);',
    '    ctx.beginPath(); ctx.arc(cx, y, 8, 0, Math.PI*2); ctx.fill();',
    '    new Array(-68, 52).forEach(dx => {',
    '      ctx.fillStyle = "#111317"; ctx.fillRect(cx+dx, y-16, 16, 32);',
    '      ctx.strokeStyle = col; ctx.lineWidth = 2.5; ctx.strokeRect(cx+dx, y-16, 16, 32);',
    '      ctx.fillStyle = col; const off = drv ? (tread % 8) : 0;',
    '      for (let ty = -12 + off; ty < 14; ty += 8) ctx.fillRect(cx+dx+3, y+ty, 10, 2);',
    '    });',
    '    ctx.fillStyle = "#abb2bf"; ctx.font = "10px sans-serif"; ctx.fillText(names[idx], cx-106, y+4);',
    '    ctx.fillStyle = drv ? "#98c379" : "#8e8e93"; ctx.fillText(drv ? "ВКЛ" : "ОТКЛ", cx+75, y+4);',
    '  });',
    '  ctx.fillStyle = is8 ? "#34c759" : "#e5c07b"; ctx.font = "bold 11px sans-serif";',
    '  ctx.fillText(is8 ? "Активно: 8 из 8 колес (100% сцепной вес)" : "Активно: 4 из 8 колес (50% сцепной вес)", 635, 230);',
    '  ctx.restore();',
    '}',
    'function loop() {',
    '  ctx.clearRect(0, 0, c.width, c.height);',
    '  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, 590, 240); ctx.clip();',
    '  const ang = -Math.min(slope, 25) * (Math.PI / 180) * 0.6;',
    '  ctx.save(); ctx.translate(80, 180); ctx.rotate(ang);',
    '  ctx.fillStyle = rCol; ctx.fillRect(-300, 0, 1200, 180);',
    '  ctx.fillStyle = "rgba(255,255,255,0.35)"; for (let gx = -200 + (ro % 60); gx < 800; gx += 60) ctx.fillRect(gx, 8, 28, 4);',
    '  let dir = rev ? -1 : 1;',
    '  if (slip) { wa += 0.35*dir; tread += 2.2*dir; tx += 0.15*dir; ro -= 0.15*dir; }',
    '  else if (stall) { wa -= 0.04; tread -= 0.3; tx -= 0.4; ro += 0.4; }',
    '  else { let v = spd * 1.4 * dir; wa += v/18; tread += v*0.9; tx += v*0.4; ro -= v*1.6; }',
    '  if (tx > 420) tx = -180; if (tx < -200) tx = 400;',
    '  sideTruck(tx, 0); ctx.restore();',
    '  ctx.fillStyle = "rgba(24,26,31,0.85)"; ctx.fillRect(10, 10, 570, 28); ctx.fillStyle = "#fff"; ctx.font = "bold 11px sans-serif"; ctx.fillText(lbl, 18, 28);',
