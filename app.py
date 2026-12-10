"""
app.py — DubFlow | Historical Drama Opening Theme
Dark crimson + gold, falling spider lilies, ink brush reveal, epic drama feel.
"""

import streamlit as st

st.set_page_config(
    page_title="DubFlow 🎬",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<div style="text-align:right; padding: 0.5rem 1rem 0;">
    <a href="dubflow-intro.html" target="_blank" style="
        font-family: serif; font-size: 0.75rem;
        letter-spacing: 0.2em; color: #d4a853;
        border: 1px solid #3d1a00; padding: 0.3rem 1rem;
        text-decoration: none; text-transform: uppercase;
    ">✦ Cinematic Intro ✦</a>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=Nunito:wght@400;700;900&display=swap');

* { margin:0; padding:0; box-sizing:border-box; }

html, body, .stApp {
    background: #080408;
    font-family: 'Nunito', sans-serif;
    overflow-x: hidden;
}
header, footer { visibility: hidden; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #110508 0%, #080408 100%);
    border-right: 1px solid #3d0a0a;
}
[data-testid="stSidebar"] * { color: #d4a853 !important; }
[data-testid="stSidebarNav"] a { color: #d4a853 !important; }

/* ═══════════════════════════════════════
   FALLING PETALS
═══════════════════════════════════════ */
#petal-canvas {
    position: fixed;
    top: 0; left: 0;
    width: 100%; height: 100%;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
}
.petal {
    position: absolute;
    top: -60px;
    font-size: 1.4rem;
    opacity: 0;
    animation: petalFall linear infinite;
    filter: drop-shadow(0 0 8px rgba(200,30,30,0.7));
}
@keyframes petalFall {
    0%   { transform: translateY(0) rotate(0deg) scale(0.8);   opacity: 0; }
    5%   { opacity: 0.9; }
    80%  { opacity: 0.6; }
    100% { transform: translateY(110vh) rotate(720deg) scale(1.2); opacity: 0; }
}

/* ═══════════════════════════════════════
   GOLD DUST PARTICLES
═══════════════════════════════════════ */
.gold-dust {
    position: fixed;
    border-radius: 50%;
    background: radial-gradient(circle, #f5d060, #d4a853);
    animation: dustFloat linear infinite;
    pointer-events: none;
    z-index: 0;
}
@keyframes dustFloat {
    0%   { transform: translateY(100vh) translateX(0) scale(0); opacity: 0; }
    10%  { opacity: 0.8; }
    90%  { opacity: 0.3; }
    100% { transform: translateY(-10vh) translateX(30px) scale(1); opacity: 0; }
}

/* ═══════════════════════════════════════
   INK BRUSH REVEAL
═══════════════════════════════════════ */
.ink-reveal {
    position: relative;
    text-align: center;
    padding: 4rem 2rem 2rem;
    z-index: 2;
}

.ink-line {
    width: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, #d4a853, transparent);
    margin: 0 auto 2rem;
    animation: inkDraw 1.5s ease forwards;
}
@keyframes inkDraw {
    to { width: 60%; }
}

.drama-badge {
    display: inline-block;
    font-family: 'Cinzel', serif;
    font-size: 0.75rem;
    letter-spacing: 0.4em;
    color: #d4a853;
    border: 1px solid #d4a853;
    padding: 0.3rem 1.5rem;
    margin-bottom: 2rem;
    animation: fadeIn 1s 0.5s both;
    text-transform: uppercase;
}

.main-title {
    font-family: 'Cinzel', serif;
    font-size: clamp(3rem, 9vw, 7rem);
    font-weight: 900;
    background: linear-gradient(135deg, #f5d060 0%, #d4a853 30%, #fff8e7 50%, #d4a853 70%, #c8960c 100%);
    background-size: 200% 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: goldShimmer 4s ease infinite, titleReveal 1.2s cubic-bezier(0.16,1,0.3,1) both;
    line-height: 1;
    text-shadow: none;
    letter-spacing: 0.05em;
}
@keyframes goldShimmer {
    0%,100% { background-position: 0% 50%; }
    50%      { background-position: 100% 50%; }
}
@keyframes titleReveal {
    from { opacity:0; transform: scale(1.3) translateY(-20px); filter: blur(10px); }
    to   { opacity:1; transform: scale(1)   translateY(0);     filter: blur(0); }
}

.subtitle-drama {
    font-family: 'Cinzel', serif;
    font-size: clamp(0.9rem, 2vw, 1.2rem);
    color: #8b6914;
    letter-spacing: 0.3em;
    text-transform: uppercase;
    margin: 0.8rem 0 2rem;
    animation: fadeIn 1s 1s both;
}

@keyframes fadeIn {
    from { opacity:0; transform: translateY(10px); }
    to   { opacity:1; transform: translateY(0); }
}

.ink-line-bottom {
    width: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, #8b6914, transparent);
    margin: 1.5rem auto 0;
    animation: inkDraw 1.5s 0.5s ease forwards;
}

/* ═══════════════════════════════════════
   DRAMA CHARACTERS (floating)
═══════════════════════════════════════ */
.drama-stage {
    position: relative;
    display: flex;
    justify-content: center;
    align-items: flex-end;
    gap: 2rem;
    padding: 2rem 1rem 1rem;
    z-index: 2;
    flex-wrap: wrap;
}

.drama-char {
    display: flex;
    flex-direction: column;
    align-items: center;
    animation: dramaFloat 4s ease-in-out infinite;
    position: relative;
}
.drama-char:nth-child(1) { animation-delay: 0s;    animation-duration: 3.8s; }
.drama-char:nth-child(2) { animation-delay: 0.6s;  animation-duration: 4.2s; }
.drama-char:nth-child(3) { animation-delay: 1.2s;  animation-duration: 3.5s; }
.drama-char:nth-child(4) { animation-delay: 1.8s;  animation-duration: 4.5s; }
.drama-char:nth-child(5) { animation-delay: 2.4s;  animation-duration: 4.0s; }

@keyframes dramaFloat {
    0%,100% { transform: translateY(0) rotate(-1deg); }
    50%      { transform: translateY(-20px) rotate(1deg); }
}

.char-figure {
    font-size: clamp(3.5rem, 7vw, 5.5rem);
    filter: drop-shadow(0 0 15px rgba(212,168,83,0.5))
            drop-shadow(0 0 40px rgba(180,20,20,0.3));
    transition: transform 0.3s, filter 0.3s;
    cursor: default;
}
.drama-char:hover .char-figure {
    transform: scale(1.2) rotate(-5deg);
    filter: drop-shadow(0 0 30px rgba(212,168,83,1))
            drop-shadow(0 0 60px rgba(212,168,83,0.5));
}

.speech-scroll {
    position: relative;
    background: linear-gradient(135deg, #1a0a00, #2d1500);
    border: 1px solid #8b6914;
    border-radius: 4px;
    padding: 0.5rem 0.9rem;
    font-size: 0.8rem;
    color: #f5d060;
    margin-bottom: 0.6rem;
    animation: scrollPop 0.6s cubic-bezier(0.34,1.56,0.64,1) both;
    white-space: nowrap;
    box-shadow: 0 0 15px rgba(212,168,83,0.2), inset 0 0 10px rgba(0,0,0,0.5);
    font-family: 'Cinzel', serif;
    letter-spacing: 0.05em;
}
.speech-scroll::before {
    content: '';
    position: absolute;
    top: 2px; left: 2px; right: 2px; bottom: 2px;
    border: 1px solid rgba(212,168,83,0.2);
    border-radius: 3px;
    pointer-events: none;
}
.speech-scroll::after {
    content: '';
    position: absolute;
    bottom: -8px; left: 50%;
    transform: translateX(-50%);
    border: 4px solid transparent;
    border-top-color: #8b6914;
}
.drama-char:nth-child(1) .speech-scroll { animation-delay: 0.3s; }
.drama-char:nth-child(2) .speech-scroll { animation-delay: 0.8s; }
.drama-char:nth-child(3) .speech-scroll { animation-delay: 1.3s; }
.drama-char:nth-child(4) .speech-scroll { animation-delay: 1.8s; }
.drama-char:nth-child(5) .speech-scroll { animation-delay: 2.3s; }

@keyframes scrollPop {
    from { transform: scale(0) translateY(10px); opacity:0; }
    to   { transform: scale(1) translateY(0);    opacity:1; }
}

.char-name {
    font-family: 'Cinzel', serif;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    color: #5a3d10;
    margin-top: 0.6rem;
    text-transform: uppercase;
}

/* ═══════════════════════════════════════
   DRAMA CTA
═══════════════════════════════════════ */
.drama-cta {
    text-align: center;
    margin: 2rem 0 1rem;
    z-index: 2;
    position: relative;
}
.cta-drama {
    display: inline-block;
    font-family: 'Cinzel', serif;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    color: #080408;
    background: linear-gradient(135deg, #f5d060, #d4a853, #f5d060);
    background-size: 200% 200%;
    padding: 0.9rem 3rem;
    border-radius: 2px;
    text-decoration: none;
    animation: goldPulse 2s ease-in-out infinite, fadeIn 1s 1.5s both;
    border: none;
    cursor: pointer;
    text-transform: uppercase;
}
@keyframes goldPulse {
    0%,100% {
        box-shadow: 0 0 20px rgba(212,168,83,0.6), 0 0 40px rgba(212,168,83,0.3);
        background-position: 0% 50%;
    }
    50% {
        box-shadow: 0 0 40px rgba(212,168,83,1), 0 0 80px rgba(212,168,83,0.5);
        background-position: 100% 50%;
    }
}

/* ═══════════════════════════════════════
   STATS
═══════════════════════════════════════ */
.drama-stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1rem;
    margin: 2.5rem 0;
    padding: 0 1rem;
    position: relative;
    z-index: 2;
}
.d-stat {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
    border-radius: 4px;
    padding: 1.5rem 1rem;
    text-align: center;
    position: relative;
    overflow: hidden;
    transition: all 0.3s;
}
.d-stat::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.d-stat::after {
    content: '';
    position: absolute;
    bottom: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.d-stat:hover {
    transform: translateY(-6px);
    border-color: #d4a853;
    box-shadow: 0 15px 30px rgba(212,168,83,0.15), 0 0 40px rgba(139,32,32,0.2);
}
.d-stat-icon { font-size: 1.8rem; margin-bottom: 0.4rem; }
.d-stat-num {
    font-family: 'Cinzel', serif;
    font-size: 2rem;
    font-weight: 900;
    background: linear-gradient(135deg, #f5d060, #d4a853);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.d-stat-lbl {
    color: #5a3d10;
    font-size: 0.8rem;
    margin-top: 0.3rem;
    letter-spacing: 0.05em;
    font-family: 'Cinzel', serif;
}

/* ═══════════════════════════════════════
   SECTION TITLES
═══════════════════════════════════════ */
.drama-section {
    text-align: center;
    margin: 3rem 0 1.5rem;
    position: relative;
    z-index: 2;
}
.drama-section-title {
    font-family: 'Cinzel', serif;
    font-size: clamp(1.3rem, 3.5vw, 2rem);
    font-weight: 900;
    color: #d4a853;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}
.drama-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1rem;
    margin: 0.8rem 0;
}
.drama-divider-line {
    height: 1px;
    width: 80px;
    background: linear-gradient(90deg, transparent, #8b6914);
}
.drama-divider-line.right {
    background: linear-gradient(90deg, #8b6914, transparent);
}
.drama-divider-gem { color: #d4a853; font-size: 0.8rem; }

/* ═══════════════════════════════════════
   PIPELINE
═══════════════════════════════════════ */
.drama-pipeline {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    padding: 1rem;
    flex-wrap: wrap;
    position: relative;
    z-index: 2;
}
.drama-pipe {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
    border-radius: 4px;
    padding: 1.5rem 1rem;
    text-align: center;
    width: 150px;
    transition: all 0.3s;
    position: relative;
}
.drama-pipe::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.drama-pipe:hover {
    border-color: #d4a853;
    transform: scale(1.08) translateY(-4px);
    box-shadow: 0 15px 30px rgba(212,168,83,0.2);
}
.pipe-ico { font-size: 2.2rem; display:block; margin-bottom:0.5rem; }
.pipe-t { color: #d4a853; font-weight:700; font-size:0.85rem; font-family:'Cinzel',serif; }
.pipe-d { color: #5a3d10; font-size:0.72rem; margin-top:0.3rem; }

.drama-arrow {
    font-size: 1.5rem;
    color: #8b2020;
    animation: arrowGlow 1.5s ease-in-out infinite;
    margin: 0 0.2rem;
    flex-shrink: 0;
    filter: drop-shadow(0 0 6px rgba(139,32,32,0.8));
}
@keyframes arrowGlow {
    0%,100% { opacity:0.4; transform: translateX(0) scale(0.9); }
    50%      { opacity:1;   transform: translateX(4px) scale(1.1); }
}

/* ═══════════════════════════════════════
   LANGUAGE SCROLL
═══════════════════════════════════════ */
.drama-lang-wrap {
    overflow: hidden;
    padding: 0.5rem 0;
    position: relative;
    z-index: 2;
    -webkit-mask: linear-gradient(90deg, transparent, black 8%, black 92%, transparent);
    mask: linear-gradient(90deg, transparent, black 8%, black 92%, transparent);
}
.drama-lang-track {
    display: flex;
    gap: 0.8rem;
    animation: dramaSroll 30s linear infinite;
    width: max-content;
}
.drama-lang-track:hover { animation-play-state: paused; }
.drama-lang-pill {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
    border-radius: 2px;
    padding: 0.5rem 1.3rem;
    color: #8b6914;
    font-size: 0.85rem;
    font-weight: 700;
    white-space: nowrap;
    font-family: 'Cinzel', serif;
    letter-spacing: 0.05em;
    transition: all 0.2s;
    cursor: default;
}
.drama-lang-pill:hover {
    background: linear-gradient(135deg, #2d0a0a, #1a0808);
    color: #f5d060;
    border-color: #d4a853;
    box-shadow: 0 0 15px rgba(212,168,83,0.3);
}
@keyframes dramaSroll {
    from { transform: translateX(0); }
    to   { transform: translateX(-50%); }
}

/* ═══════════════════════════════════════
   PRICING
═══════════════════════════════════════ */
.drama-pricing {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    max-width: 760px;
    margin: 0 auto 3rem;
    padding: 0 1rem;
    position: relative;
    z-index: 2;
}
.dp-card {
    border-radius: 4px;
    padding: 2rem;
    text-align: center;
    position: relative;
    overflow: hidden;
    animation: fadeIn 0.8s both;
}
.dp-free {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
}
.dp-pro {
    background: linear-gradient(160deg, #1a0808, #0d0308, #1a1000);
    border: 2px solid #d4a853;
    box-shadow: 0 0 60px rgba(212,168,83,0.15), inset 0 0 40px rgba(212,168,83,0.03);
    animation-delay: 0.2s;
}
.dp-pro::before {
    content: '✦ IMPERIAL ✦';
    position: absolute;
    top: 0; left: 0; right: 0;
    background: linear-gradient(135deg, #8b2020, #d4a853, #8b2020);
    color: #080408;
    font-size: 0.7rem;
    font-weight: 900;
    padding: 0.4rem;
    letter-spacing: 0.3em;
    font-family: 'Cinzel', serif;
}
.dp-name {
    font-family: 'Cinzel', serif;
    font-size: 1.2rem;
    font-weight: 700;
    color: #d4a853;
    margin-top: 1.5rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
}
.dp-price {
    font-family: 'Cinzel', serif;
    font-size: 3rem;
    font-weight: 900;
    background: linear-gradient(135deg, #f5d060, #d4a853);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0.5rem 0 0.2rem;
}
.dp-period { color: #5a3d10; font-size: 0.85rem; margin-bottom: 1.5rem; font-family: 'Cinzel', serif; }
.dp-feat {
    color: #8b6914;
    font-size: 0.85rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid #1a0a00;
    font-family: 'Cinzel', serif;
}
.dp-feat-pro {
    color: #d4a853;
    font-size: 0.85rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid #1a0800;
    font-family: 'Cinzel', serif;
}

/* ═══════════════════════════════════════
   FOOTER
═══════════════════════════════════════ */
.drama-footer {
    text-align: center;
    padding: 2rem;
    border-top: 1px solid #1a0800;
    margin-top: 2rem;
    position: relative;
    z-index: 2;
}
.drama-footer span {
    color: #3d1a00;
    font-size: 0.8rem;
    font-family: 'Cinzel', serif;
    letter-spacing: 0.1em;
}
</style>

<!-- ══ PETAL + DUST LAYER ══ -->
<div id="petal-canvas"></div>

<script>
(function(){
    const canvas = document.getElementById('petal-canvas');

    // Red spider lily petals
    const petals = ['🌸','🌺','🍂','🌹'];
    for(let i=0; i<25; i++){
        const p = document.createElement('div');
        p.className = 'petal';
        p.textContent = petals[Math.floor(Math.random()*petals.length)];
        p.style.cssText = `
            left: ${Math.random()*100}%;
            font-size: ${0.8+Math.random()*1.2}rem;
            animation-duration: ${8+Math.random()*14}s;
            animation-delay: ${Math.random()*12}s;
            filter: drop-shadow(0 0 8px rgba(180,20,20,0.8)) hue-rotate(${Math.random()*20-10}deg);
        `;
        canvas.appendChild(p);
    }

    // Gold dust
    for(let i=0; i<20; i++){
        const g = document.createElement('div');
        g.className = 'gold-dust';
        const size = 1.5+Math.random()*3;
        g.style.cssText = `
            width:${size}px; height:${size}px;
            left:${Math.random()*100}%;
            animation-duration:${10+Math.random()*15}s;
            animation-delay:${Math.random()*15}s;
        `;
        canvas.appendChild(g);
    }
})();
</script>

<!-- ══ INK BRUSH HERO ══ -->
<div class="ink-reveal">
    <div class="ink-line"></div>
    <div class="drama-badge">✦ &nbsp; AI Video Localization &nbsp; ✦</div>
    <div class="main-title">DubFlow</div>
    <div class="subtitle-drama">🎋 Speak Every Language · Rule Every Screen 🎋</div>
    <div class="ink-line-bottom"></div>
</div>

<!-- ══ DRAMA CHARACTERS ══ -->
<div class="drama-stage">
    <div class="drama-char">
        <div class="speech-scroll">¡Hola! 🇪🇸</div>
        <div class="char-figure">🧝‍♀️</div>
        <div class="char-name">Spanish</div>
    </div>
    <div class="drama-char">
        <div class="speech-scroll">नमस्ते! 🇮🇳</div>
        <div class="char-figure">🧙‍♂️</div>
        <div class="char-name">Hindi</div>
    </div>
    <div class="drama-char">
        <div class="speech-scroll">⚔️ DubFlow ⚔️</div>
        <div class="char-figure">🤺</div>
        <div class="char-name">AI Engine</div>
    </div>
    <div class="drama-char">
        <div class="speech-scroll">こんにちは! 🇯🇵</div>
        <div class="char-figure">🧜‍♀️</div>
        <div class="char-name">Japanese</div>
    </div>
    <div class="drama-char">
        <div class="speech-scroll">Bonjour! 🇫🇷</div>
        <div class="char-figure">🧚‍♀️</div>
        <div class="char-name">French</div>
    </div>
</div>

<div class="drama-cta">
    <span class="cta-drama">✦ Begin Your Journey ✦</span>
</div>

<!-- ══ STATS ══ -->
<div class="drama-stats">
    <div class="d-stat">
        <div class="d-stat-icon">🌏</div>
        <div class="d-stat-num">20+</div>
        <div class="d-stat-lbl">Kingdoms</div>
    </div>
    <div class="d-stat">
        <div class="d-stat-icon">⏳</div>
        <div class="d-stat-num">2hr</div>
        <div class="d-stat-lbl">Max (Emperor)</div>
    </div>
    <div class="d-stat">
        <div class="d-stat-icon">⚡</div>
        <div class="d-stat-num">~2m</div>
        <div class="d-stat-lbl">Per Minute</div>
    </div>
    <div class="d-stat">
        <div class="d-stat-icon">✨</div>
        <div class="d-stat-num">₹0</div>
        <div class="d-stat-lbl">To Begin</div>
    </div>
</div>

<!-- ══ PIPELINE ══ -->
<div class="drama-section">
    <div class="drama-section-title">The Sacred Pipeline</div>
    <div class="drama-divider">
        <div class="drama-divider-line"></div>
        <div class="drama-divider-gem">✦</div>
        <div class="drama-divider-line right"></div>
    </div>
</div>
<div class="drama-pipeline">
    <div class="drama-pipe">
        <span class="pipe-ico">📜</span>
        <div class="pipe-t">Upload</div>
        <div class="pipe-d">Your scroll (video)</div>
    </div>
    <div class="drama-arrow">⟶</div>
    <div class="drama-pipe">
        <span class="pipe-ico">👂</span>
        <div class="pipe-t">Transcribe</div>
        <div class="pipe-d">Groq Whisper</div>
    </div>
    <div class="drama-arrow">⟶</div>
    <div class="drama-pipe">
        <span class="pipe-ico">🗺️</span>
        <div class="pipe-t">Translate</div>
        <div class="pipe-d">LLaMA 70B</div>
    </div>
    <div class="drama-arrow">⟶</div>
    <div class="drama-pipe">
        <span class="pipe-ico">🔔</span>
        <div class="pipe-t">Neural Voice</div>
        <div class="pipe-d">edge-tts</div>
    </div>
    <div class="drama-arrow">⟶</div>
    <div class="drama-pipe">
        <span class="pipe-ico">🏆</span>
        <div class="pipe-t">Download</div>
        <div class="pipe-d">MP4 + SRT</div>
    </div>
</div>

<!-- ══ LANGUAGES ══ -->
<div class="drama-section">
    <div class="drama-section-title">20+ Kingdoms Speak</div>
    <div class="drama-divider">
        <div class="drama-divider-line"></div>
        <div class="drama-divider-gem">🌸</div>
        <div class="drama-divider-line right"></div>
    </div>
</div>
<div class="drama-lang-wrap">
    <div class="drama-lang-track">
        <span class="drama-lang-pill">🇪🇸 Spanish</span>
        <span class="drama-lang-pill">🇮🇳 Hindi</span>
        <span class="drama-lang-pill">🇫🇷 French</span>
        <span class="drama-lang-pill">🇩🇪 German</span>
        <span class="drama-lang-pill">🇧🇷 Portuguese</span>
        <span class="drama-lang-pill">🇮🇹 Italian</span>
        <span class="drama-lang-pill">🇯🇵 Japanese</span>
        <span class="drama-lang-pill">🇨🇳 Chinese</span>
        <span class="drama-lang-pill">🇸🇦 Arabic</span>
        <span class="drama-lang-pill">🇰🇷 Korean</span>
        <span class="drama-lang-pill">🇮🇳 Tamil</span>
        <span class="drama-lang-pill">🇮🇳 Telugu</span>
        <span class="drama-lang-pill">🇮🇳 Bengali</span>
        <span class="drama-lang-pill">🇮🇳 Marathi</span>
        <span class="drama-lang-pill">🇵🇰 Urdu</span>
        <span class="drama-lang-pill">🇳🇱 Dutch</span>
        <span class="drama-lang-pill">🇸🇪 Swedish</span>
        <span class="drama-lang-pill">🇹🇷 Turkish</span>
        <span class="drama-lang-pill">🇻🇳 Vietnamese</span>
        <span class="drama-lang-pill">🇹🇭 Thai</span>
        <span class="drama-lang-pill">🇪🇸 Spanish</span>
        <span class="drama-lang-pill">🇮🇳 Hindi</span>
        <span class="drama-lang-pill">🇫🇷 French</span>
        <span class="drama-lang-pill">🇩🇪 German</span>
        <span class="drama-lang-pill">🇧🇷 Portuguese</span>
        <span class="drama-lang-pill">🇮🇹 Italian</span>
        <span class="drama-lang-pill">🇯🇵 Japanese</span>
        <span class="drama-lang-pill">🇨🇳 Chinese</span>
        <span class="drama-lang-pill">🇸🇦 Arabic</span>
        <span class="drama-lang-pill">🇰🇷 Korean</span>
        <span class="drama-lang-pill">🇮🇳 Tamil</span>
        <span class="drama-lang-pill">🇮🇳 Telugu</span>
        <span class="drama-lang-pill">🇮🇳 Bengali</span>
        <span class="drama-lang-pill">🇮🇳 Marathi</span>
        <span class="drama-lang-pill">🇵🇰 Urdu</span>
        <span class="drama-lang-pill">🇳🇱 Dutch</span>
        <span class="drama-lang-pill">🇸🇪 Swedish</span>
        <span class="drama-lang-pill">🇹🇷 Turkish</span>
        <span class="drama-lang-pill">🇻🇳 Vietnamese</span>
        <span class="drama-lang-pill">🇹🇭 Thai</span>
    </div>
</div>

<!-- ══ PRICING ══ -->
<div class="drama-section">
    <div class="drama-section-title">Choose Your Rank</div>
    <div class="drama-divider">
        <div class="drama-divider-line"></div>
        <div class="drama-divider-gem">⚔️</div>
        <div class="drama-divider-line right"></div>
    </div>
</div>
<div class="drama-pricing">
    <div class="dp-card dp-free">
        <div class="dp-name">Wanderer</div>
        <div class="dp-price">₹0</div>
        <div class="dp-period">forever · no tribute needed</div>
        <div class="dp-feat">✦ 3 scrolls per day</div>
        <div class="dp-feat">✦ Up to 45 min per scroll</div>
        <div class="dp-feat">✦ All 20+ kingdoms</div>
        <div class="dp-feat">✦ SRT subtitles</div>
        <div class="dp-feat">✦ No card needed</div>
    </div>
    <div class="dp-card dp-pro">
        <div class="dp-name">Emperor</div>
        <div class="dp-price">₹299</div>
        <div class="dp-period">per moon · rule unlimited</div>
        <div class="dp-feat-pro">🔥 Unlimited scrolls</div>
        <div class="dp-feat-pro">🔥 Up to 2 hours per scroll</div>
        <div class="dp-feat-pro">🔥 All 20+ kingdoms</div>
        <div class="dp-feat-pro">🔥 Priority processing</div>
        <div class="dp-feat-pro">🔥 QA review chamber</div>
    </div>
</div>

<div class="drama-footer">
    <span>✦ &nbsp; Forged with Groq · edge-tts · Streamlit · Supabase · Neon &nbsp; ✦</span>
</div>
""", unsafe_allow_html=True)