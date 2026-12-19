/**
 * ResearchAgentHeaderFootnote — ResearchAgentHeaderFootnote
 * 100% self-contained: one file, React 18 + the imports below. Fonts load from
 * Google Fonts; images/media load from cdn.header.design.
 *
 *
 */
// @ts-nocheck
'use client'
import { gsap } from 'gsap'
import * as THREE from 'three'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js'
import { useEffect, useRef, useState } from 'react'


const FONTS = ["https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500;9..40,600&family=Geist+Mono:wght@400;500&display=swap"]

const CSS = String.raw`
.hd-footnote { position: relative; min-height: 100vh; }
.hd-footnote {
  --ink: #05060c;
  --ink-2: #0b0d18;
  --cyan: #5ee7ff;
  --violet: #a397ff;
  --spark: #ff5fd8;
  --hot: #eafcff;
  --paper: #eef2fb;
  --text: #eef1f8;
  --muted: rgba(236, 241, 250, 0.62);
  --line: rgba(170, 210, 255, 0.14);
  --glass: rgba(10, 12, 22, 0.58);
  --sans: "DM Sans", system-ui, sans-serif;
  --mono: "Geist Mono", ui-monospace, monospace;
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
}
.hd-footnote, .hd-footnote * { box-sizing: border-box; margin: 0; padding: 0; }
.hd-footnote { background: var(--ink); color-scheme: dark; overflow-x: clip; }
.hd-footnote { background: var(--ink); color: var(--text); font-family: var(--sans); -webkit-font-smoothing: antialiased; position: relative; overflow-x: clip; }
.hd-footnote a { color: inherit; text-decoration: none; }
.hd-footnote button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
.hd-footnote sup { font-size: 0.55em; line-height: 0; }
.hd-footnote .backdrop { position: absolute; inset: 0; z-index: 0; pointer-events: none; }
.hd-footnote .backdrop .pin { position: sticky; top: 0; height: 100vh; overflow: hidden; }
.hd-footnote .field { position: absolute; inset: 0; width: 100%; height: 100%; display: block; z-index: 0; }
.hd-footnote .field-fallback { display: none; }
.hd-footnote.no-gl .field { display: none; }
.hd-footnote.no-gl .field-fallback {
  display: block; position: absolute; inset: 0; z-index: 0;
  background:
    radial-gradient(60% 50% at 50% 78%, rgba(80, 110, 255, 0.45), transparent 70%),
    repeating-linear-gradient(90deg, rgba(94, 231, 255, 0.16) 0 6px, transparent 6px 14px),
    var(--ink);
  -webkit-mask: radial-gradient(80% 70% at 50% 85%, #000 30%, transparent 75%);
          mask: radial-gradient(80% 70% at 50% 85%, #000 30%, transparent 75%);
}
.hd-footnote .loader {
  position: absolute; left: 0; right: 0; top: 0; height: 100vh; z-index: 50; display: flex; align-items: center; justify-content: center;
  background: var(--ink); pointer-events: none;
}
.hd-footnote .loader-word { font: 500 clamp(30px, 4vw, 44px)/1 var(--sans); letter-spacing: -0.04em; min-width: 1px; }
.hd-footnote .loader-mark { font: 500 clamp(20px, 2.4vw, 28px)/1 var(--sans); color: var(--cyan); margin-left: 2px; display: inline-block; transform-origin: 50% 100%; }
.hd-footnote .nav-layer { position: absolute; inset: 0; z-index: 20; pointer-events: none; }
.hd-footnote .nav {
  position: sticky; top: 0; z-index: 20; pointer-events: auto;
  display: flex; align-items: center; justify-content: space-between;
  padding: 24px clamp(18px, 2.8vw, 40px);
}
.hd-footnote .nav::before {
  content: ""; position: absolute; inset: 0; z-index: -1; opacity: 0; transition: opacity 0.5s;
  background: linear-gradient(rgba(5, 6, 12, 0.82), rgba(5, 6, 12, 0));
}
.hd-footnote .nav.scrolled::before { opacity: 1; }
.hd-footnote .logo { font: 600 26px/1 var(--sans); letter-spacing: -0.06em; display: inline-flex; align-items: flex-start; }
.hd-footnote .logo sup, .hd-footnote .b-mark sup, .hd-footnote .badge sup { font: 600 0.55em/1 var(--sans); letter-spacing: 0; color: var(--cyan); margin-left: 1px; line-height: 1; position: relative; top: -0.1em; }
.hd-footnote .nav-pill {
  display: flex; align-items: center; gap: 6px; padding: 6px 6px 6px 22px; border-radius: 999px;
  background: rgba(12, 14, 26, 0.55); border: 1px solid var(--line);
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
}
.hd-footnote .links { display: flex; gap: 26px; margin-right: 14px; font-size: 15px; }
.hd-footnote .links a { color: var(--muted); transition: color 0.25s; }
.hd-footnote .links a:hover { color: var(--text); }
.hd-footnote .btn-paper, .hd-footnote .btn-ink {
  display: inline-flex; align-items: center; gap: 12px; height: 48px; padding: 0 8px 0 22px; border-radius: 999px;
  font: 500 16px/1 var(--sans); letter-spacing: -0.04em; transition: transform 0.35s var(--ease-out), box-shadow 0.35s;
}
.hd-footnote .btn-paper { background: var(--paper); color: var(--ink); }
.hd-footnote .btn-ink { background: rgba(7, 8, 16, 0.78); color: var(--text); border: 1px solid rgba(140, 220, 255, 0.22); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
.hd-footnote .btn-paper i, .hd-footnote .btn-ink i {
  width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; font-style: normal; font-size: 15px;
  transition: transform 0.35s var(--ease-out);
}
.hd-footnote .btn-paper i { background: var(--ink); color: var(--paper); }
.hd-footnote .btn-ink i { background: var(--cyan); color: var(--ink); }
.hd-footnote .btn-paper:hover, .hd-footnote .btn-ink:hover { transform: translateY(-2px); }
.hd-footnote .btn-paper:hover i, .hd-footnote .btn-ink:hover i { transform: rotate(45deg); }
.hd-footnote .btn-ink:hover { box-shadow: 0 10px 40px -10px rgba(80, 120, 255, 0.55); }
.hd-footnote .btn-paper.small { height: 40px; font-size: 14px; padding-left: 16px; gap: 10px; }
.hd-footnote .btn-paper.small i { width: 28px; height: 28px; font-size: 13px; }
.hd-footnote .hero { position: relative; z-index: 2; display: flex; justify-content: center; padding-top: clamp(118px, 22vh, 200px); }
.hd-footnote .hero-copy {
  text-align: center; display: flex; flex-direction: column; align-items: center; gap: 18px; padding: 0 20px;
  opacity: calc(1 - var(--f, 0)); translate: 0 calc(var(--f, 0) * -50px);
}
.hd-footnote .hero-copy::before {   
  content: ""; position: absolute; z-index: -1; left: 50%; top: 46%; width: min(1100px, 100vw); height: 120%;
  translate: -50% -50%; pointer-events: none;
  background: radial-gradient(closest-side, rgba(5, 6, 12, 0.72), rgba(5, 6, 12, 0.4) 55%, transparent);
}
.hd-footnote .hero-copy { position: relative; isolation: isolate; }
.hd-footnote .badge {
  display: inline-flex; align-items: center; gap: 8px; padding: 7px 14px 7px 12px; border-radius: 999px;
  font-size: 14px; letter-spacing: -0.03em; color: var(--muted); background: rgba(7, 8, 16, 0.6); border: 1px solid var(--line);
  -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px);
}
.hd-footnote .badge sup { font-size: 15px; top: 0; }
.hd-footnote .badge b { color: var(--cyan); font-weight: 500; transition: transform 0.3s var(--ease-out); }
.hd-footnote .badge:hover b { transform: translateX(3px); }
.hd-footnote h1 {
  font: 500 min(5.4vw, 9vh, 80px)/1 var(--sans); letter-spacing: -0.06em; max-width: 14ch;
  text-shadow: 0 2px 40px rgba(5, 6, 12, 0.65);
}
.hd-footnote h1 .ln { display: block; }
.hd-footnote h1 em, .hd-footnote h2 em { font-style: normal; }
.hd-footnote h1 em, .hd-footnote h2 em { background: linear-gradient(100deg, #eafcff 0%, var(--cyan) 35%, var(--violet) 80%); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hd-footnote .sub { font-size: clamp(16px, 1.35vw, 20px); font-weight: 300; letter-spacing: -0.02em; line-height: 1.4; color: var(--muted); max-width: 60ch; text-shadow: 0 1px 20px rgba(5, 6, 12, 0.9); }
.hd-footnote .ctas { display: flex; gap: 12px; margin-top: 10px; }
.hd-footnote .brief-wrap { position: relative; z-index: 3; display: flex; justify-content: center; margin-top: clamp(18px, 2.6vh, 28px); padding: 0 20px;
  scale: var(--g, 1); transform-origin: 50% 0; }
.hd-footnote .brief {
  --paper-bg: #f1eee6; --paper-ink: #151722; --paper-muted: #6c6f7b;
  width: min(1020px, 100%); border-radius: 28px; padding: 20px 26px 18px;
  background: linear-gradient(180deg, rgba(13, 16, 30, 0.8), rgba(7, 8, 16, 0.86));
  border: 1px solid rgba(140, 220, 255, 0.16);
  box-shadow: 0 -1px 0 rgba(180, 230, 255, 0.12) inset, 0 40px 120px -30px rgba(0, 0, 0, 0.9), 0 0 80px -30px rgba(80, 110, 255, 0.35);
  -webkit-backdrop-filter: blur(22px) saturate(1.2); backdrop-filter: blur(22px) saturate(1.2);
}
.hd-footnote .b-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.hd-footnote .b-mark { font: 600 17px/1 var(--sans); letter-spacing: -0.05em; display: inline-flex; align-items: flex-start; }
.hd-footnote .b-mark em { font: 400 12px/1 var(--mono); font-style: normal; color: var(--muted); margin-left: 10px; letter-spacing: 0.08em; text-transform: uppercase; align-self: center; }
.hd-footnote .b-qs { display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
.hd-footnote .q-chip {
  display: inline-flex; align-items: center; gap: 8px; padding: 4px 13px 4px 4px; border-radius: 999px;
  font: 400 13px/1 var(--sans); letter-spacing: -0.02em; color: var(--muted);
  border: 1px solid var(--line); transition: background 0.25s, color 0.25s, border-color 0.25s;
}
.hd-footnote .q-chip img { width: 26px; height: 26px; border-radius: 50%; object-fit: cover; filter: grayscale(0.6); transition: filter 0.3s; }
.hd-footnote .q-chip b { font-weight: 500; color: var(--text); }
.hd-footnote .q-chip:hover { color: var(--text); border-color: rgba(140, 220, 255, 0.35); }
.hd-footnote .q-chip:hover img { filter: none; }
.hd-footnote .q-chip[aria-selected="true"] { background: var(--paper); color: #3a3d48; border-color: var(--paper); }
.hd-footnote .q-chip[aria-selected="true"] b { color: var(--ink); }
.hd-footnote .q-chip[aria-selected="true"] img { filter: none; }
.hd-footnote .b-ask { display: flex; align-items: center; gap: 18px; padding: 20px 0 18px; }
.hd-footnote .ask-face {
  width: 64px; height: 64px; border-radius: 50%; object-fit: cover; flex: none;
  box-shadow: 0 0 0 3px rgba(7, 8, 16, 0.9), 0 0 0 4px rgba(94, 231, 255, 0.55), 0 10px 30px -8px rgba(0, 0, 0, 0.8);
}
.hd-footnote .ask-body { min-width: 0; }
.hd-footnote .ask-who { display: block; font: 400 13.5px/1.3 var(--sans); letter-spacing: -0.02em; color: var(--muted); margin-bottom: 6px; }
.hd-footnote .ask-who b { font-weight: 500; color: var(--text); }
.hd-footnote .ask-who span::before { content: "· "; }
.hd-footnote .b-q { display: inline; font: 500 clamp(20px, 2.2vw, 28px)/1.2 var(--sans); letter-spacing: -0.04em; }
.hd-footnote .q-rest { color: transparent; }
.hd-footnote .caret { display: inline-block; width: 2px; height: 0.9em; background: var(--cyan); margin: 0 1px -0.1em; opacity: 0; }
.hd-footnote .caret.on { animation: hd-footnote-blink 0.8s steps(1) infinite; }
@keyframes hd-footnote-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
.hd-footnote .b-cols { display: grid; grid-template-columns: 1.12fr 1fr; gap: 28px; }
.hd-footnote .kicker { display: block; font: 500 11px/1 var(--mono); letter-spacing: 0.12em; text-transform: uppercase; color: rgba(140, 220, 255, 0.7); margin-bottom: 14px; }
.hd-footnote .kicker .for { color: var(--muted); letter-spacing: 0.08em; margin-left: 6px; }
.hd-footnote .desk { list-style: none; display: grid; grid-template-columns: 1fr 1fr; gap: 16px 14px; padding: 4px 2px 0; }
.hd-footnote .clip {
  position: relative; display: flex; flex-direction: column; gap: 6px; padding: 16px 14px 12px;
  background: var(--paper-bg); color: var(--paper-ink); border-radius: 3px;
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.6) inset, 0 14px 26px -14px rgba(0, 0, 0, 0.9), 0 2px 4px rgba(0, 0, 0, 0.35);
  rotate: -1.2deg; transition: rotate 0.5s var(--ease-out), translate 0.5s var(--ease-out), box-shadow 0.4s, filter 0.4s, opacity 0.4s;
}
.hd-footnote .clip:nth-child(2) { rotate: 1.4deg; }
.hd-footnote .clip:nth-child(3) { rotate: 0.8deg; }
.hd-footnote .clip:nth-child(4) { rotate: -1.6deg; }
.hd-footnote .clip .tape {   
  position: absolute; top: -9px; left: 50%; width: 54px; height: 18px; translate: -50% 0; rotate: -4deg;
  background: rgba(225, 236, 255, 0.42); border-left: 1px dashed rgba(255, 255, 255, 0.4); border-right: 1px dashed rgba(255, 255, 255, 0.4);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.15);
}
.hd-footnote .clip:nth-child(2n) .tape { rotate: 5deg; left: 40%; }
.hd-footnote .clip-n {   
  position: absolute; top: 10px; right: 10px; width: 22px; height: 22px; border-radius: 50%;
  display: grid; place-items: center; font: 500 11px/1 var(--mono); color: var(--paper-muted);
  border: 1px dashed rgba(21, 23, 34, 0.3); transition: background 0.3s, color 0.3s, border-color 0.3s, scale 0.4s cubic-bezier(0.34, 1.8, 0.5, 1);
}
.hd-footnote .clip-o .yr { white-space: nowrap; }
.hd-footnote .clip-o { font: 400 10.5px/1.3 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; color: var(--paper-muted); padding-right: 28px; }
.hd-footnote .clip strong { font: 500 14.5px/1.25 var(--sans); letter-spacing: -0.03em; }
.hd-footnote .clip-q { font: 400 13.5px/1.4 var(--sans); letter-spacing: -0.015em; color: #2b2e3a; margin-top: 2px; }
.hd-footnote .clip-q mark {   
  color: inherit; padding: 0 2px; -webkit-box-decoration-break: clone; box-decoration-break: clone;
  background: linear-gradient(100deg, rgba(94, 231, 255, 0.0) 0, rgba(94, 231, 255, 0.62) 4%, rgba(94, 231, 255, 0.5) 96%, rgba(94, 231, 255, 0) 100%) no-repeat 0 60% / 0% 72%;
  transition: background-size 0.8s linear;
}
.hd-footnote .clip.reading .clip-q mark, .hd-footnote .clip.quoted .clip-q mark { background-size: 100% 72%; }
.hd-footnote .clip-st { margin-top: auto; padding-top: 4px; font: 400 10.5px/1 var(--mono); letter-spacing: 0.04em; color: var(--paper-muted); }
.hd-footnote .clip.reading { rotate: 0deg; translate: 0 -6px; box-shadow: 0 1px 0 rgba(255, 255, 255, 0.6) inset, 0 24px 40px -16px rgba(0, 0, 0, 0.95), 0 0 0 2px rgba(94, 231, 255, 0.7); }
.hd-footnote .clip.reading .clip-st { color: #0e7f99; }
.hd-footnote .clip.quoted .clip-n { background: var(--paper-ink); color: var(--paper-bg); border: 1px solid var(--paper-ink); scale: 1.08; }
.hd-footnote .clip.quoted .clip-st { color: #0e7f99; }
.hd-footnote .clip.hl { translate: 0 -4px; box-shadow: 0 1px 0 rgba(255, 255, 255, 0.6) inset, 0 24px 40px -16px rgba(0, 0, 0, 0.95), 0 0 0 2px var(--cyan); }
.hd-footnote .clip.ping { animation: hd-footnote-ping 1.2s var(--ease-out); }
@keyframes hd-footnote-ping { 0% { box-shadow: 0 0 0 0 rgba(94, 231, 255, 0.9); } 100% { box-shadow: 0 0 0 16px rgba(94, 231, 255, 0); } }
.hd-footnote .clip.skip { background: #bdbdc2; }
.hd-footnote .clip.skip > :not(.memo):not(.tape) { filter: grayscale(1); opacity: 0.7; }
.hd-footnote .clip.skip strong { text-decoration: line-through; text-decoration-color: rgba(21, 23, 34, 0.5); }
.hd-footnote .memo {   
  position: relative; align-self: flex-end; margin: 4px -6px -2px 0; max-width: 92%; padding: 9px 10px 10px;
  font: 500 12.5px/1.3 var(--sans); letter-spacing: -0.02em; color: #1d1530; background: #c9bcff;
  box-shadow: 0 8px 14px -8px rgba(0, 0, 0, 0.7); rotate: 3deg;
  opacity: 0; translate: 6px -6px; transition: opacity 0.4s, translate 0.5s var(--ease-out);
}
.hd-footnote .clip.skip .memo { opacity: 1; translate: 0 0; }
.hd-footnote .b-draft { position: relative; padding-left: 26px; border-left: 1px solid var(--line); display: flex; flex-direction: column; }
.hd-footnote .draft { display: grid; gap: 14px; }
.hd-footnote .draft p { font: 300 clamp(17px, 1.5vw, 20px)/1.5 var(--sans); letter-spacing: -0.02em; color: var(--text); }
.hd-footnote .draft .w { opacity: 0; filter: blur(4px); transition: opacity 0.35s, filter 0.35s; }
.hd-footnote .draft .w.on { opacity: 1; filter: blur(0); }
.hd-footnote .key {   
  font-weight: 400; color: #fff; padding-bottom: 5px;
  -webkit-box-decoration-break: clone; box-decoration-break: clone;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 10' preserveAspectRatio='none'%3E%3Cpath d='M2 6.5C30 3 52 8 80 5.2S140 2.4 168 5.6c10 1.1 20 .6 30-1.2' fill='none' stroke='%235ee7ff' stroke-width='2.4' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat 0 100% / 0% 9px;
  transition: background-size 0.7s cubic-bezier(0.5, 0, 0.3, 1);
}
.hd-footnote .key.on { background-size: 100% 9px; }
.hd-footnote .fn {   
  display: inline-grid; place-items: center; min-width: 19px; height: 19px; padding: 0 5px; margin: 0 2px; border-radius: 3px;
  font: 500 10.5px/1 var(--mono); color: var(--paper-ink); background: var(--paper-bg); vertical-align: 0.5em;
  box-shadow: 0 3px 6px -2px rgba(0, 0, 0, 0.6); rotate: -5deg;
  transform: scale(0); transition: transform 0.4s cubic-bezier(0.34, 1.8, 0.5, 1), background 0.2s, box-shadow 0.2s, rotate 0.3s;
}
.hd-footnote .fn.on { transform: scale(1); }
.hd-footnote .fn:hover, .hd-footnote .fn.hl { background: var(--cyan); rotate: 0deg; box-shadow: 0 0 18px rgba(94, 231, 255, 0.7); }
.hd-footnote .reply {
  margin-top: auto; padding: 14px 16px 12px; border-radius: 16px 16px 16px 4px; position: relative;
  background: rgba(163, 151, 255, 0.12); border: 1px solid rgba(163, 151, 255, 0.28);
  opacity: 0; translate: 0 10px; transition: opacity 0.6s, translate 0.6s var(--ease-out);
}
.hd-footnote .reply p { font: 400 15px/1.45 var(--sans); letter-spacing: -0.02em; color: #e4e0ff; }
.hd-footnote .reply .sig { display: block; margin-top: 6px; font: 400 11px/1 var(--mono); letter-spacing: 0.06em; color: var(--violet); }
.hd-footnote .reply.on { opacity: 1; translate: 0 0; }
.hd-footnote .b-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 20px; padding-top: 14px; border-top: 1px solid var(--line); }
.hd-footnote .b-hint { font: 400 12px/1.3 var(--mono); color: rgba(236, 241, 250, 0.42); }
.hd-footnote .b-actions { display: flex; gap: 8px; }
.hd-footnote .chip-btn { display: inline-flex; align-items: center; gap: 8px; font: 500 13px/1 var(--sans); letter-spacing: -0.03em; padding: 10px 14px; border-radius: 999px; border: 1px solid var(--line); color: var(--muted); transition: color 0.25s, border-color 0.25s, background 0.25s; }
.hd-footnote .chip-btn:hover { color: var(--text); border-color: rgba(140, 220, 255, 0.4); }
.hd-footnote .chip-btn.solid { background: var(--paper); color: var(--ink); border-color: var(--paper); padding: 5px 14px 5px 5px; }
.hd-footnote .chip-btn.solid img { width: 24px; height: 24px; border-radius: 50%; object-fit: cover; }
.hd-footnote .statement { position: relative; z-index: 2; min-height: 100svh; display: flex; align-items: flex-end; justify-content: center; padding: 0 20px 12svh; }
.hd-footnote .st-copy { text-align: center; max-width: 44ch; }
.hd-footnote .st-copy h2 { font: 500 clamp(36px, 4.6vw, 66px)/1 var(--sans); letter-spacing: -0.06em; margin-bottom: 16px; }
.hd-footnote .st-copy p { font-size: clamp(16px, 1.35vw, 20px); font-weight: 300; letter-spacing: -0.02em; line-height: 1.4; color: var(--muted); }
@media (max-width: 900px) {
.hd-footnote .links { display: none; }
.hd-footnote .nav-pill { padding: 5px; }
.hd-footnote .b-cols { grid-template-columns: 1fr; gap: 18px; }
.hd-footnote .b-draft { padding-left: 0; border-left: 0; padding-top: 18px; border-top: 1px solid var(--line); }
}
@media (max-width: 560px) {
.hd-footnote .nav { padding: 18px 16px; }
.hd-footnote .logo { font-size: 23px; }
.hd-footnote .hero { padding-top: 112px; }
.hd-footnote h1 { font-size: clamp(38px, 11vw, 50px); max-width: none; }
.hd-footnote h1 .ln { display: inline; }
.hd-footnote .badge { font-size: 13px; white-space: nowrap; }
.hd-footnote .badge-new { display: none; }
.hd-footnote .br { display: none; }
.hd-footnote .sub { font-size: 15.5px; }
.hd-footnote .ctas { flex-direction: column; width: 100%; max-width: 300px; }
.hd-footnote .ctas > * { justify-content: space-between; }
.hd-footnote .brief-wrap { padding: 0 12px; margin-top: 40px; }
.hd-footnote .brief { padding: 16px 14px 14px; border-radius: 22px; }
.hd-footnote .b-head { flex-direction: column; align-items: flex-start; gap: 12px; }
.hd-footnote .b-qs { justify-content: flex-start; }
.hd-footnote .b-ask { align-items: flex-start; gap: 14px; padding: 16px 0 14px; }
.hd-footnote .ask-face { width: 48px; height: 48px; }
.hd-footnote .desk { grid-template-columns: 1fr; gap: 18px; }
.hd-footnote .q-chip { padding-right: 11px; }
.hd-footnote .b-foot { flex-direction: column; align-items: flex-start; }
}
@media (prefers-reduced-motion: reduce) {
.hd-footnote .caret.on { animation: none; }
.hd-footnote .clip, .hd-footnote .clip-q mark, .hd-footnote .key { transition: none; }
.hd-footnote .draft .w { transition: none; }
}
`

/* static markup — the effect below brings it to life */
const MARKUP = String.raw`
  <div class="backdrop" aria-hidden="true"><div class="pin">
    <canvas class="field" id="field"></canvas>
    <div class="field-fallback"></div>
  </div></div>
  <div class="loader" id="loader" aria-hidden="true">
    <span class="loader-word" id="loaderWord"></span><sup class="loader-mark" id="loaderMark">5</sup>
  </div>
  <div class="nav-layer">
  <header class="nav" id="nav">
    <button class="logo" id="logo" aria-label="Agents-Kit v5.0, replay intro">agents-kit<sup>5</sup></button>
    <div class="nav-pill">
      <nav class="links" aria-label="Main">
        <a href="#brief">How it routes</a>
        <a href="#playground">Live Router</a>
        <a href="#catalog">155 Skills</a>
        <a href="#packs">7 Packs</a>
      </nav>
      <a class="btn-paper small" href="https://github.com/hienpham0344/Agent-kit" target="_blank" rel="noreferrer"><span>GitHub v5.0</span><i>↗</i></a>
    </div>
  </header>
  </div>
  <main>
    <section class="hero" id="hero">
      <div class="hero-copy" id="heroCopy">
        <a class="badge" id="badge" href="#playground"><sup>5</sup><span><span class="badge-new">New — </span>v5.0 Anti-Token Router cuts skill prompt bloat by 99.99%</span> <b>→</b></a>
        <h1 id="title"><span class="ln">The agent skill kit</span> <span class="ln">that <em>routes with proof.</em></span></h1>
        <p class="sub" id="sub">Agents-Kit indexes 155 verified engineering skills, 7 modular packs and 16 Dual-Brain subagents —<br class="br"> mounting only the exact SKILL.md rules your task cites.</p>
        <div class="ctas" id="ctas">
          <a class="btn-ink" href="#playground" id="start"><span>Try live router</span><i>↗</i></a>
          <button class="btn-paper" id="watch"><span>Watch a route</span><i>↗</i></button>
        </div>
      </div>
    </section>
    <section class="brief-wrap" id="brief">
      <div class="brief" id="panel">
        <header class="b-head">
          <span class="b-mark">agents-kit<sup>5</sup> <em>router</em></span>
          <div class="b-qs" id="questions" role="tablist" aria-label="Engineering prompts routed this week"></div>
        </header>
        <div class="b-ask">
          <img crossorigin="anonymous" class="ask-face" id="askFace" src="https://cdn.header.design/assets/footnote/amara.jpg" alt="">
          <div class="ask-body">
            <span class="ask-who"><b id="askName">Amara Osei</b> asked <span id="askRole">City councillor, Ward 7</span></span>
            <p class="b-q" id="qText"></p><span class="caret" id="caret"></span>
          </div>
        </div>
        <div class="b-cols">
          <div class="b-sources" id="sources">
            <span class="kicker">On the desk</span>
            <ol class="desk" id="srcList"></ol>
          </div>
          <div class="b-draft">
            <span class="kicker">The brief <span class="for" id="forName">for Amara</span></span>
            <div class="draft" id="draft" aria-live="polite"></div>
            <div class="reply" id="note"><p id="noteText"></p><span class="sig">— Agents-Kit v5.0</span></div>
          </div>
        </div>
        <footer class="b-foot">
          <span class="b-hint">Tap a number to see the SKILL.md clipping it came from.</span>
          <div class="b-actions"><button class="chip-btn" id="again">Route it again</button><button class="chip-btn solid" id="send"><img crossorigin="anonymous" id="sendFace" src="https://cdn.header.design/assets/footnote/amara.jpg" alt=""><span id="sendLabel">Send to Amara</span></button></div>
        </footer>
      </div>
    </section>
    <section class="statement" id="statement">
      <div class="st-copy">
        <h2>Every skill, <em>footnoted.</em></h2>
        <p>If a skill lacks 50+ lines of concrete engineering guardrails, it stays quarantined in _incubator. Zero prompt slop.</p>
      </div>
    </section>
  </main>
`

export default function ResearchAgentHeaderFootnote() {
  // bumping the key remounts the hero, which replays its intro
  const [run, setRun] = useState(0)
  return <Scene key={run} onReplay={() => setRun((n) => n + 1)} />
}

function Scene({ onReplay }) {
  const ref = useRef(null)
  useEffect(() => {
    FONTS.forEach((href) => {
      if (document.querySelector(`link[href="${href}"]`)) return
      const l = document.createElement('link')
      l.rel = 'stylesheet'; l.href = href
      document.head.appendChild(l)
    })
    return runHero(ref.current, onReplay)
  }, [])
  return (
    <>
      <style>{CSS}</style>
      <div ref={ref} className="hd-footnote" dangerouslySetInnerHTML={{ __html: MARKUP }} />
    </>
  )
}

/* =====================================================================
   The hero's original scripts, run against this component only. `document`
   and `window` below are thin wrappers: queries stay inside the hero, the
   old <html>/<body> is this component's root, and every listener, timer and
   animation frame is released when the component unmounts.
   ===================================================================== */
function runHero(rootEl, onReplay) {
  let alive = true
  const cleanups = [], timers = new Set()
  const G = globalThis, D = G.document
  const __replay = () => { G.scrollTo(0, 0); onReplay() }
  const addEventListener = (t, f, o) => { G.addEventListener(t, f, o); cleanups.push(() => G.removeEventListener(t, f, o)) }
  const removeEventListener = (t, f, o) => G.removeEventListener(t, f, o)
  const requestAnimationFrame = (f) => (alive ? G.requestAnimationFrame(f) : 0)
  const cancelAnimationFrame = (id) => G.cancelAnimationFrame(id)
  const setTimeout = (f, ms, ...a) => { const id = G.setTimeout(() => { timers.delete(id); if (alive) f(...a) }, ms); timers.add(id); return id }
  const setInterval = (f, ms, ...a) => { const id = G.setInterval(() => { if (alive) f(...a) }, ms); timers.add(id); return id }
  const clearTimeout = (id) => { timers.delete(id); G.clearTimeout(id) }
  const clearInterval = (id) => { timers.delete(id); G.clearInterval(id) }
  const isRootSel = (s) => /^\s*(html|body|:root)\s*$/.test(s)
  const document = new Proxy(D, {
    get(t, k) {
      switch (k) {
        case 'documentElement': case 'body': return rootEl
        case 'querySelector': return (s) => (isRootSel(s) ? rootEl : rootEl.querySelector(s))
        case 'querySelectorAll': return (s) => rootEl.querySelectorAll(s)
        case 'getElementById': return (id) => rootEl.querySelector('#' + CSS_ESCAPE(id))
        case 'getElementsByClassName': return (c) => rootEl.getElementsByClassName(c)
        case 'getElementsByTagName': return (n) => rootEl.getElementsByTagName(n)
        case 'addEventListener': return (ty, f, o) => { t.addEventListener(ty, f, o); cleanups.push(() => t.removeEventListener(ty, f, o)) }
        case 'createElement': return (tag, o) => { const el = t.createElement(tag, o); if (String(tag).toLowerCase() === 'img') el.crossOrigin = 'anonymous'; return el }
      }
      const v = Reflect.get(t, k)
      return typeof v === 'function' ? v.bind(t) : v
    },
  })
  const LIBS = { gsap }
  const window = new Proxy(G, {
    get(t, k) {
      if (k in LIBS) return LIBS[k]
      switch (k) {
        case 'document': return document
        case 'addEventListener': return addEventListener
        case 'removeEventListener': return removeEventListener
        case 'requestAnimationFrame': return requestAnimationFrame
        case 'setTimeout': return setTimeout
        case 'setInterval': return setInterval
        case 'clearTimeout': return clearTimeout
        case 'clearInterval': return clearInterval
      }
      const v = Reflect.get(t, k)
      return typeof v === 'function' && /^[a-z]/.test(String(k)) ? v.bind(t) : v
    },
    set(t, k, v) { return Reflect.set(t, k, v) },
  })
  const self = window
  // CDN images are CORS-enabled: ask for it so canvases/WebGL can read them
  const Image = function (w, h) { const i = new G.Image(w, h); i.crossOrigin = 'anonymous'; return i }
  const CSS_ESCAPE = (s) => (G.CSS && G.CSS.escape ? G.CSS.escape(s) : s);
  ;

  /* classic (non-module) scripts share this scope, like globals on a page */

  ;
  const modules = [
      async () => {
        const __m_field = (() => {
        // The reading field — three.js.
        //
        // Geometry: RINGS tori sit on a circle of radius R, each torus's axis along the circle's tangent, so neighbours
        // overlap into a dome (the reference uses the same ring-of-rings idea with a dash texture). Here the surface is
        // drawn procedurally in the fragment shader as a regular grid of short strokes with gaps (lines of type),
        // so the dome reads like pages of glowing text. The text scrolls round each ring (one turn per 8.3 s, the
        // reference's loop), which is what makes it look like it is turning pages.
        //
        // Light: cool cyan/blue/violet strokes, a reading sweep orbiting the dome, magenta citation sparks while uFlare is up
        // (a source was just quoted). The cursor is a reading lamp (screen-space falloff around uMouse) and a click sends a
        // ripple out from the click point (uClick). Bloom via UnrealBloomPass.
        //
        // Pose: setPose({x,y,z,rx,rz}) — app.js interpolates scroll keyframes and passes them in.
        // Returns null when WebGL is missing; the page then shows the CSS glow (.no-gl).






        const RINGS = 30;
        const R = 0.8775;          // circle radius (reference: 1 × root .585 × model 1.5)
        const RING_R = 1.097;      // torus radius
        const TUBE = 0.22;         // tube radius

        const vert = /* glsl */ `
        attribute float aRing;
        varying vec2 vUv;
        varying float vFace;
        varying float vAng;     // 0..1 position around the big circle (continuous, not per ring)
        varying float vDepth;   // 0 near .. 1 far, for depth fade
        void main() {
          vUv = uv;
          vec4 lp = instanceMatrix * vec4(position, 1.0);
          vAng = atan(lp.y, lp.x) / 6.28318 + 0.5;
          mat4 m = modelMatrix * instanceMatrix;
          vec4 wp = m * vec4(position, 1.0);
          vec3 n = normalize(mat3(m) * normal);
          vFace = abs(dot(n, normalize(cameraPosition - wp.xyz)));
          vec4 vp = viewMatrix * wp;
          vDepth = clamp((-vp.z - 2.4) / 4.2, 0.0, 1.0);
          gl_Position = projectionMatrix * vp;
        }`;

        // Look: crisp short strokes on a regular grid (with ~30% dropped, like gaps between words), coloured by where they sit
        // on the big circle — a cool cyan → electric blue → violet cycle that drifts slowly. A reading sweep orbits the
        // circle (uTime / SWEEP): strokes at its head go ice-white, a trail behind it fades back to colour. Quoting a source
        // (uFlare) lights magenta citation sparks. Grazing strokes are suppressed (vFace^3) so silhouettes stay clean.
        const frag = /* glsl */ `
        uniform float uTime, uSpin, uReveal, uFlare, uLamp;
        uniform vec2 uMouse, uRes;
        uniform vec3 uClick;
        uniform vec3 uCyan, uBlue, uViolet, uIce, uSpark;
        varying vec2 vUv;
        varying float vFace;
        varying float vAng;
        varying float vDepth;

        float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

        vec3 cool(float t) {             // cyan → blue → violet → blue → cyan
          t = fract(t) * 3.0;
          return t < 1.0 ? mix(uCyan, uBlue, t) : t < 2.0 ? mix(uBlue, uViolet, t - 1.0) : mix(uViolet, uCyan, t - 2.0);
        }

        void main() {
          const float ROWS = 260.0, COLS = 34.0;
          float v = vUv.x * ROWS + uSpin * ROWS;           // lines along the ring, scrolling with the spin
          float row = floor(v);
          float fy = fract(v);
          float x = vUv.y * COLS;                          // strokes round the tube
          float cell = floor(x);
          float fx = fract(x);
          float seed = h(vec2(cell, row + floor(vAng * 30.0 + 0.5) * 613.0));
          if (seed < 0.3) discard;                         // gaps

          float wx = fwidth(x) * 0.7, wy = fwidth(v) * 0.7;
          float ix = smoothstep(0.18 - wx, 0.18 + wx, fx) * (1.0 - smoothstep(0.82 - wx, 0.82 + wx, fx));
          float iy = smoothstep(0.42 - wy, 0.42 + wy, fy) * (1.0 - smoothstep(0.58 - wy, 0.58 + wy, fy));
          float ink = ix * iy;
          if (ink < 0.003) discard;

          float born = smoothstep(seed - 0.12, seed, uReveal * 1.12);

          // reading sweep: head + fading trail behind it as it orbits the circle
          float behind = fract(fract(uTime / 6.5) - vAng);           // 0 at the head, grows behind it
          float head = exp(-behind * behind * 260.0) + exp(-(1.0 - behind) * (1.0 - behind) * 900.0) * 0.5;
          float trail = exp(-behind * 3.2);

          // citation sparks (more while a source is quoted)
          float spark = step(0.985 - uFlare * 0.05, h(vec2(row * 0.5, cell + 41.0)));

          // cursor lamp + click ripple (screen space)
          vec2 frag = gl_FragCoord.xy / uRes.y;
          float d = length(frag - uMouse);
          float lamp = exp(-d * d * 24.0) * uLamp;
          float age = uTime - uClick.z;
          float wave = exp(-pow((length(frag - uClick.xy) - age * 0.8) * 11.0, 2.0)) * exp(-age * 1.5) * step(0.0, age);

          float face = pow(vFace, 2.2);
          float depth = mix(1.0, 0.35, vDepth);
          vec3 col = cool(vAng + uTime * 0.02 + vDepth * 0.25);
          col = mix(col, uSpark, spark * (0.5 + 0.5 * uFlare));
          col = mix(col, uIce, clamp(head * 0.9 + lamp * 0.6 + wave * 0.8, 0.0, 1.0));
          float glow = 0.3 + 0.9 * trail + 1.5 * head + 0.9 * spark * (0.4 + uFlare) + 0.7 * lamp + 0.9 * wave + 0.15 * uFlare;
          gl_FragColor = vec4(col * ink * face * depth * glow * born, 1.0);
        }`;

        function createField(canvas) {
          let renderer;
          try {
            renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: "high-performance" });
          } catch (e) { return null; }
          if (!renderer.getContext()) return null;

          // background via scene.background (not setClearColor) so it goes through the colour pipeline like everything else
          const scene = new THREE.Scene();
          scene.background = new THREE.Color(0x05060c);
          const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
          camera.position.set(0, -0.021, 8.39);

          // the ring of rings
          const geo = new THREE.TorusGeometry(RING_R, TUBE, 22, 200);
          const uniforms = {
            uTime: { value: 0 }, uSpin: { value: 0 }, uReveal: { value: 0 }, uFlare: { value: 0 }, uLamp: { value: 0 },
            uMouse: { value: new THREE.Vector2(-9, -9) }, uRes: { value: new THREE.Vector2(1, 1) },
            uClick: { value: new THREE.Vector3(-9, -9, -99) },
            uCyan: { value: new THREE.Color("#3fd8ff") }, uBlue: { value: new THREE.Color("#3b6bff") }, uViolet: { value: new THREE.Color("#8a5cff") },
            uIce: { value: new THREE.Color("#e9fbff") }, uSpark: { value: new THREE.Color("#ff4fd8") },
          };
          const mat = new THREE.ShaderMaterial({
            vertexShader: vert, fragmentShader: frag, uniforms,
            transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
          });
          const mesh = new THREE.InstancedMesh(geo, mat, RINGS);
          const aRing = new Float32Array(RINGS);
          const m = new THREE.Matrix4(), q = new THREE.Quaternion(), zAxis = new THREE.Vector3(0, 0, 1);
          for (let i = 0; i < RINGS; i++) {
            const a = (i / RINGS) * Math.PI * 2;
            const tangent = new THREE.Vector3(-Math.sin(a), Math.cos(a), 0);
            q.setFromUnitVectors(zAxis, tangent);
            m.compose(new THREE.Vector3(Math.cos(a) * R, Math.sin(a) * R, 0), q, new THREE.Vector3(1, 1, 1));
            mesh.setMatrixAt(i, m);
            aRing[i] = i / RINGS;
          }
          geo.setAttribute("aRing", new THREE.InstancedBufferAttribute(aRing, 1));
          mesh.frustumCulled = false;

          const group = new THREE.Group();     // scroll pose (the reference's "Object" group)
          const inner = new THREE.Group();     // pointer drift + intro scale
          inner.add(mesh);
          group.add(inner);
          scene.add(group);

          // post: bloom
          const composer = new EffectComposer(renderer);
          composer.addPass(new RenderPass(scene, camera));
          const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.6, 0.45, 0.45);
          composer.addPass(bloom);
          // UnrealBloomPass glows ~1.7× stronger after r160 at the same settings (bloom off = identical);
          // .30 on the live site's r182 matches .6 on r160 (measured), so the gallery and the component look the same.
          if (+THREE.REVISION > 160) bloom.strength = 0.3;
          composer.addPass(new OutputPass());

          let scale = 1, w = 1, h = 1, slow = 0, frames = 0;
          const dprCap = 1.5;
          function resize() {
            w = canvas.clientWidth || innerWidth; h = canvas.clientHeight || innerHeight;   // the pinned canvas, not the window
            const dpr = Math.min(devicePixelRatio || 1, dprCap) * scale;
            renderer.setPixelRatio(dpr);
            renderer.setSize(w, h, false);
            composer.setPixelRatio(dpr);
            composer.setSize(w, h);
            camera.aspect = w / h;
            camera.zoom = w / h < 0.8 ? 0.7 : 1;   // reference: mobile camera zoom .7
            camera.updateProjectionMatrix();
            uniforms.uRes.value.set(w * dpr, h * dpr);
          }
          resize();
          addEventListener("resize", resize);

          const tilt = { x: 0, y: 0 };
          return {
            uniforms, group, inner, camera,
            setPose(p) {
              group.position.set(p.x, p.y, p.z);
              group.rotation.set(p.rx, 0, p.rz);
            },
            render(t, dt, s) {
              uniforms.uTime.value = t;
              uniforms.uSpin.value = s.spin;
              uniforms.uReveal.value = s.reveal;
              uniforms.uFlare.value = s.flare;
              uniforms.uLamp.value = s.lamp;
              // pointer in field units (y up, 0..1 of height)
              uniforms.uMouse.value.set(s.mx * (w / h), 1 - s.my);
              // camera tilt: max 1° each way, eased .6 s (reference TILT control) + a little drift of the field itself
              const k = 1 - Math.exp(-dt / 0.2);
              tilt.x += ((s.my - 0.5) * -0.035 - tilt.x) * k;
              tilt.y += ((s.mx - 0.5) * -0.035 - tilt.y) * k;
              camera.rotation.set(tilt.x * 0.5, tilt.y * 0.5, 0);
              inner.rotation.set(tilt.x * 2.2, tilt.y * 2.2, 0);
              inner.scale.setScalar(s.grow);
              composer.render(dt);
              // adaptive resolution: if frames run slow, drop the render scale once
              if (dt > 0.03) slow++; frames++;
              if (frames === 90) { if (slow > 45 && scale > 0.6) { scale = 0.6; resize(); } frames = slow = 0; }
            },
            click(mx, my, t) { uniforms.uClick.value.set(mx * (w / h), 1 - my, t); },
          };
        }

        return { createField };
        })();
        // Footnote hero — page logic.
        //
        // Beats (from tranquil-495tmg.peachworlds.com, see field.js for the scene):
        //   loader  0–1.05 s  wordmark types, footnote mark lands, loader lifts away
        //   T0      nav .0 · badge .1 · title lines .2/.3 · sub .45 · CTAs .6 (offsetY 20 + fade, like the reference's spring)
        //           field opens from T0+.1 over 2.6 s (scale .55 → 1, words appear) · brief panel rises at T0+.8 · first run T0+2
        //   scroll  (smoothed like Lenis, ~1.2 s feel) hero copy fades by .55 vh · panel scales 1 → 1.2 over 0 → .55 vh
        //           field: dome (rotX −π/2) → lifted out of view at .45 vh → descends with a quarter turn into a flat
        //           disc when the statement section fills the screen (keyframes below, linear like the reference)
        //   click   on the page sends a highlight ripple through the field; the cursor is a reading lamp
        //   brief   each run types the question, reads 4 sources (quoted ones flare the field), writes the brief with
        //           footnote marks, then a margin note. Marks and sources point at each other on hover/tap.
        const { createField } = __m_field;

        const $ = (s) => document.querySelector(s);
        const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

        // ---------- the demo research runs ----------
        const RUNS = [
          {
            chip: "Next.js + UI craft",
            who: { name: "Hanna Lindqvist", first: "Hanna", role: "Frontend lead, SaaS platform", face: "https://cdn.header.design/assets/footnote/hanna.jpg" },
            q: "How do we ship a Next.js 16 dashboard without generic AI card bloat?",
            src: [
              { t: "nextjs-app-router-deep-dive", o: "skills/frontend-mastery · v5.0", q: "Stream async RSC boundaries with Suspense; isolate interactive filters in leaf client islands." },
              { t: "dashboard-tables-charts-architecture", o: "skills/frontend-mastery · v5.0", q: "Lead with dense tabular hierarchy and primary KPIs instead of nested metric card walls." },
              { t: "impeccable", o: "skills/design-uiux · v5.0", q: "Eliminate generic 3-card grids, neon glass clichés, and unanchored decorative chrome." },
              { t: "ui-ux-pro-max", o: "skills/_incubator · stub", skip: "Quarantined stub (<50 lines)" },
            ],
            brief: [
              "Stream {Server Components at the route boundary} and keep interactive table filters in leaf client islands.[1]",
              "Replace generic AI card bloat with {hairline tabular density and editorial typographic hierarchy}.[2,3]",
            ],
            note: "Hanna — ui-ux-pro-max stays quarantined in _incubator (<50 lines), so only 3 verified SKILL.md specs mounted.",
          },
          {
            chip: "FastAPI + AppSec",
            who: { name: "Marco Bellini", first: "Marco", role: "Staff engineer, core APIs", face: "https://cdn.header.design/assets/footnote/marco.jpg" },
            q: "Audit our FastAPI OAuth & MCP endpoints against prompt injection",
            src: [
              { t: "fastapi-production", o: "skills/stacks · v5.0", q: "Enforce lifespan-scoped dependencies, strict Pydantic v2 bounds, and typed error envelopes." },
              { t: "mcp-streamable-http-oauth-security", o: "skills/ai-llm · v5.0", q: "Validate RFC 8707 resource indicators, PKCE, and origin-bound Streamable HTTP sessions." },
              { t: "external-content-sanitizer", o: "skills/security-threat · v5.0", q: "Treat retrieved payloads and MCP tool outputs as untrusted; strip instruction overrides." },
              { t: "oauth-quick-notes", o: "skills/_incubator · stub", skip: "Quarantined stub (<50 lines)" },
            ],
            brief: [
              "Gate FastAPI + MCP routes with {strict Pydantic v2 validation and RFC 8707 audience-bound OAuth tokens}.[1,2]",
              "Pass every external tool response through {untrusted payload sanitization} before agent reasoning.[3]",
            ],
            note: "Marco — skipped the <50-line _incubator stub and cited 3 production AppSec skills.",
          },
          {
            chip: "99.99% token cut",
            who: { name: "Amara Osei", first: "Amara", role: "Platform architect, agent infra", face: "https://cdn.header.design/assets/footnote/amara.jpg" },
            q: "Why does mounting 300 skills tank our coding agent accuracy?",
            src: [
              { t: "agents-kit-router", o: "skills/ops-guardrails · v5.0", q: "On-demand routing shrinks startup skill context from 335,709 raw tokens down to 47 tokens." },
              { t: "token-optimization", o: "skills/ops-guardrails · v5.0", q: "Bound file reads, bypass routing on trivial chatter, and load full SKILL.md bodies lazily." },
              { t: "context-engineering-and-subagents", o: "skills/ai-llm · v5.0", q: "Delegate multi-file recon and heavy edits to scoped Dual-Brain subagents to prevent drift." },
              { t: "agent-prompt-dump", o: "skills/_incubator · draft", skip: "Unverified draft excluded" },
            ],
            brief: [
              "Eagerly loading 300 skills floods attention; lazy routing cuts {335,709 -> 47 tokens} (99.99% saved).[1,2]",
              "Combine Top-2 verified skill mounting with {scoped Dual-Brain subagents} so active context stays razor-sharp.[3]",
            ],
            note: "Amara — benchmarked at 100.0% Top-1, 100% Top-3 recall, 94.0% Agent selection, and 10/10 chatter bypass across 155 active skills.",
          },
        ];

        // ---------- elements ----------
        const el = {
          loader: $("#loader"), loaderWord: $("#loaderWord"), loaderMark: $("#loaderMark"),
          nav: $("#nav"), logo: $("#logo"), badge: $("#badge"), lines: [...document.querySelectorAll("#title .ln")],
          sub: $("#sub"), ctas: $("#ctas"), heroCopy: $("#heroCopy"), panel: $("#panel"), brief: $("#brief"),
          statement: $("#statement"), qs: $("#questions"), qText: $("#qText"), caret: $("#caret"),
          srcList: $("#srcList"), draft: $("#draft"), note: $("#note"), noteText: $("#noteText"), again: $("#again"), watch: $("#watch"),
          askFace: $("#askFace"), askName: $("#askName"), askRole: $("#askRole"), forName: $("#forName"), sendFace: $("#sendFace"), sendLabel: $("#sendLabel"),
        };

        // ---------- the field ----------
        const field = createField($("#field"));
        if (!field) document.documentElement.classList.add("no-gl");

        const S = { spin: 0, reveal: 0, grow: 0.55, flare: 0, lamp: 0, mx: 0.5, my: 0.45, lampTarget: 0 };

        // scroll keyframes in viewport heights → group pose. Linear between keys (the reference's handles are linear).
        const DOME = { x: 0, y: -0.87, z: 3.996, rx: -Math.PI / 2, rz: 0 };
        const UP = { x: 0, y: 3.27, z: 3.996, rx: -Math.PI / 2, rz: 0 };
        // disc: lying flat, tipped .1 rad toward the camera, pushed back, a quarter turn in its own plane
        const DISC = { x: 0, y: 0.72, z: 1.5, rx: -Math.PI / 2 + 0.1, rz: Math.PI / 2 };
        let keys = [];
        function buildKeys() {
          const vh = innerHeight;
          const st = el.statement.offsetTop / vh;        // statement fills the view at this scroll
          const disc = { ...DISC, y: innerWidth / vh < 0.8 ? 0.15 : DISC.y };   // portrait: sit lower, nearer the copy
          keys = [[0, DOME], [0.45, UP], [Math.max(0.6, st - 0.9), UP], [st, disc], [st + 2, disc]];
        }
        function poseAt(p) {
          let i = 0;
          while (i < keys.length - 2 && p > keys[i + 1][0]) i++;
          const [p0, a] = keys[i], [p1, b] = keys[i + 1];
          const k = Math.min(1, Math.max(0, (p - p0) / (p1 - p0 || 1)));
          const o = {};
          for (const n in a) o[n] = a[n] + (b[n] - a[n]) * k;
          return o;
        }

        // ---------- scroll ----------
        // scroll = how far the hero (its root) has gone past the top of the view, so it also works inside a longer page
        const ROOT = document.querySelector("main").parentElement;
        const rootY = () => Math.max(0, -ROOT.getBoundingClientRect().top);
        let scrollTarget = rootY(), scrollSmooth = scrollTarget;
        addEventListener("scroll", () => { scrollTarget = rootY(); }, { passive: true });
        function applyScroll(vhP) {
          // hero copy fades as it leaves (reference: section fade on hero-trigger)
          const fade = Math.min(1, vhP / 0.55);
          el.heroCopy.style.setProperty("--f", fade.toFixed(3));
          // panel grows 1 → 1.2 over the first .55 vh (reference dashboard 1 → 1.3)
          const grow = innerWidth > 900 ? 1 + 0.2 * Math.min(1, Math.max(0, vhP / 0.55)) : 1;
          el.brief.style.setProperty("--g", grow.toFixed(4));
          el.nav.classList.toggle("scrolled", vhP > 0.05);
        }

        // ---------- pointer ----------
        const inRoot = (e) => { const r = ROOT.getBoundingClientRect(); return e.clientY >= r.top && e.clientY <= r.bottom; };
        const fieldXY = (e) => { const c = document.getElementById("field"), r = c ? c.getBoundingClientRect() : { left: 0, top: 0, width: innerWidth, height: innerHeight }; return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
        addEventListener("pointermove", (e) => {
          if (!inRoot(e)) { S.lampTarget = 0; return; }
          [S.mx, S.my] = fieldXY(e);
          S.lampTarget = e.pointerType === "touch" ? 0 : 1;
        });
        document.addEventListener("pointerleave", () => { S.lampTarget = 0; });
        addEventListener("pointerdown", (e) => {
          if (!field || !inRoot(e) || e.target.closest("a, button, .brief")) return;
          field.click(...fieldXY(e), clock);
          S.flare = Math.max(S.flare, 0.5);
        });

        // ---------- the brief ----------
        // Every run is built at full size up front (hidden parts are only transparent), so the panel never changes height
        // while it writes itself — the page below it (and the field's scroll keys) stays put. measure() reserves the tallest run.
        let runIndex = 0, runToken = 0, autoTimer = 0, userPicked = false;
        const sleep = (ms, token) => new Promise((res, rej) => setTimeout(() => (token === runToken ? res() : rej("stale")), reduce ? Math.min(ms, 60) : ms));

        function renderChips() {
          el.qs.innerHTML = "";
          RUNS.forEach((r, i) => {
            const b = document.createElement("button");
            b.className = "q-chip"; b.type = "button"; b.role = "tab";
            b.innerHTML = `<img crossorigin="anonymous" src="${r.who.face}" alt=""><span><b>${r.who.first}</b> ${r.chip.toLowerCase()}</span>`;
            b.setAttribute("aria-selected", i === runIndex);
            b.addEventListener("click", () => { userPicked = true; run(i); });
            el.qs.appendChild(b);
          });
        }
        function markChips() { [...el.qs.children].forEach((b, i) => b.setAttribute("aria-selected", i === runIndex)); }

        function linkHi(n, on) {
          el.srcList.querySelector(`.clip[data-n="${n}"]`)?.classList.toggle("hl", on);
          el.draft.querySelectorAll(`.fn[data-n~="${n}"]`).forEach((f) => f.classList.toggle("hl", on));
        }

        // build the whole run, hidden
        function build(R) {
          const W = R.who;
          el.askFace.src = W.face; el.askName.textContent = W.name; el.askRole.textContent = W.role;
          el.forName.textContent = "for " + W.first; el.sendFace.src = W.face; el.sendLabel.textContent = "Send to " + W.first;

          // question: typed part + caret + the rest (transparent) so the line wraps the same from the first letter
          el.qText.innerHTML = "";
          const typed = document.createElement("span"), rest = document.createElement("span");
          rest.className = "q-rest"; rest.textContent = R.q;
          el.qText.append("“", typed, el.caret, rest, "”");

          // sources as paper clippings: tape, a stamped number, the quoted line under a highlighter (or a sticky note)
          el.srcList.innerHTML = "";
          R.src.forEach((s, i) => {
            const li = document.createElement("li");
            li.className = "clip" + (s.skip ? " is-skip" : ""); li.dataset.n = i + 1;
            li.innerHTML = `
              <span class="tape" aria-hidden="true"></span>
              <span class="clip-n">${i + 1}</span>
              <span class="clip-o">${s.o.replace(/ · (\S+)$/, '<span class="yr"> · $1</span>')}</span>
              <strong>${s.t}</strong>
              ${s.skip ? `<span class="memo">Set aside — ${s.skip.toLowerCase()}</span>` : `<span class="clip-q"><mark>${s.q}</mark></span>`}
              <span class="clip-st">on the pile</span>`;
            li.addEventListener("pointerenter", () => linkHi(i + 1, true));
            li.addEventListener("pointerleave", () => linkHi(i + 1, false));
            el.srcList.appendChild(li);
          });

          el.draft.innerHTML = "";
          const reveal = [];          // ordered list of things to switch on: words, key underlines and footnote tags
          R.brief.forEach((text) => {
            const p = document.createElement("p");
            let host = p, key = null;
            text.split(/(\[[\d,]+\]|\{|\})/).filter(Boolean).forEach((part) => {
              if (part === "{") { key = document.createElement("span"); key.className = "key"; p.appendChild(key); host = key; return; }
              if (part === "}") { reveal.push({ node: key, key: true }); host = p; key = null; return; }
              const m = part.match(/^\[([\d,]+)\]$/);
              if (m) {
                const ns = m[1].split(",");
                const b = document.createElement("button");
                b.className = "fn"; b.type = "button"; b.dataset.n = ns.join(" "); b.textContent = ns.join(",");
                b.setAttribute("aria-label", "Source " + ns.join(" and "));
                b.addEventListener("pointerenter", () => ns.forEach((n) => linkHi(n, true)));
                b.addEventListener("pointerleave", () => ns.forEach((n) => linkHi(n, false)));
                b.addEventListener("click", () => {
                  ns.forEach((n) => { const row = el.srcList.querySelector(`.clip[data-n="${n}"]`); if (!row) return; row.classList.remove("ping"); void row.offsetWidth; row.classList.add("ping"); });
                  S.flare = Math.max(S.flare, 0.7);
                });
                p.appendChild(b); reveal.push({ node: b, fn: true });
              } else {
                part.split(/(\s+)/).forEach((w) => {
                  if (!w) return;
                  if (/^\s+$/.test(w)) { host.appendChild(document.createTextNode(w)); return; }
                  const sp = document.createElement("span"); sp.className = "w"; sp.textContent = w;
                  host.appendChild(sp); reveal.push({ node: sp });
                });
              }
            });
            reveal.push({ pause: true });
            el.draft.appendChild(p);
          });
          el.noteText.textContent = R.note; el.note.classList.remove("on");
          el.panel.classList.remove("done");
          return { typed, rest, rows: [...el.srcList.children], reveal };
        }

        // reserve the tallest run so switching questions doesn't shift the page either
        function measure() {
          el.panel.style.minHeight = "";
          let max = 0;
          RUNS.forEach((R) => { build(R); max = Math.max(max, el.panel.offsetHeight); });
          el.panel.style.minHeight = max + "px";
        }

        async function run(i) {
          const token = ++runToken;
          clearTimeout(autoTimer);
          runIndex = i; markChips();
          const R = RUNS[i];
          const B = build(R);
          if (reduce) { // calm version: show the finished brief at once, no typing or reading pass
            B.typed.textContent = R.q; B.rest.textContent = "";
            B.rows.forEach((row, k) => { const st = row.querySelector(".clip-st");
              if (R.src[k].skip) { row.classList.add("skip"); st.textContent = "not used"; }
              else { row.classList.add("quoted"); st.textContent = "quoted"; } });
            B.reveal.forEach((r) => r.node && r.node.classList.add("on"));
            el.note.classList.add("on"); el.panel.classList.add("done");
            return;
          }
          try {
            el.caret.classList.add("on");
            for (let k = 1; k <= R.q.length; k++) {
              B.typed.textContent = R.q.slice(0, k); B.rest.textContent = R.q.slice(k);
              await sleep(26, token);
            }
            el.caret.classList.remove("on");
            await sleep(300, token);
            for (let k = 0; k < B.rows.length; k++) {
              const row = B.rows[k], st = row.querySelector(".clip-st");
              row.classList.add("reading"); st.textContent = "reading…";
              await sleep(820, token);
              row.classList.remove("reading");
              if (R.src[k].skip) { row.classList.add("skip"); st.textContent = "not used"; }
              else { row.classList.add("quoted"); st.textContent = "quoted"; S.flare = 1; }
              await sleep(240, token);
            }
            for (const r of B.reveal) {
              if (r.pause) { await sleep(220, token); continue; }
              r.node.classList.add("on");
              await sleep(r.fn ? 160 : r.key ? 120 : 42, token);
            }
            el.note.classList.add("on");
            el.panel.classList.add("done");
            // keep the demo moving through the questions until someone picks one
            autoTimer = setTimeout(() => { if (token === runToken) run((runIndex + 1) % RUNS.length); }, userPicked ? 16000 : 7000);
          } catch (e) { /* a newer run took over */ }
        }

        el.again.addEventListener("click", () => run(runIndex));
        el.watch.addEventListener("click", () => {
          const y = el.brief.getBoundingClientRect().top + scrollY - (innerHeight - el.panel.offsetHeight * (innerWidth > 900 ? 1.2 : 1)) / 2;
          scrollTo({ top: Math.max(0, y), behavior: reduce ? "auto" : "smooth" });
          run(runIndex);
        });

        // ---------- loader + intro ----------
        const ease = { expo: "expo.out", soft: "power3.out" };
        let clock = 0, introTl = null, revealTw = null;

        function intro() {
          introTl?.kill(); revealTw?.kill();
          runToken++; clearTimeout(autoTimer);
          const parts = [el.nav, el.badge, ...el.lines, el.sub, el.ctas];
          gsap.set(parts, { opacity: 0, y: 20 });
          gsap.set(el.panel, { opacity: 0, y: 80 });
          gsap.set(el.loader, { opacity: 1, y: 0, display: "flex" });
          gsap.set(el.loaderMark, { opacity: 0, y: -14, scale: 0.6 });
          el.loaderWord.textContent = "";
          S.reveal = 0; S.grow = 0.55;
          runIndex = 0; markChips(); build(RUNS[0]);

          const word = "agents-kit";
          const tl = gsap.timeline();
          introTl = tl;
          // loader: type the word (0–.5 s), drop the mark (.55), lift away (.8–1.05)
          for (let i = 0; i < word.length; i++) tl.call(() => { el.loaderWord.textContent = word.slice(0, i + 1); }, null, 0.06 * i);
          tl.to(el.loaderMark, { opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(2.4)" }, 0.55);
          tl.to(el.loader, { opacity: 0, y: -24, duration: 0.3, ease: "power2.in" }, 0.8);
          tl.set(el.loader, { display: "none" }, 1.1);

          const T0 = 1.0;
          tl.to(el.nav, { opacity: 1, y: 0, duration: 0.9, ease: ease.expo }, T0);
          tl.to(el.badge, { opacity: 1, y: 0, duration: 0.9, ease: ease.expo }, T0 + 0.1);
          el.lines.forEach((l, i) => tl.to(l, { opacity: 1, y: 0, duration: 1.1, ease: ease.expo }, T0 + 0.2 + i * 0.1));
          tl.to(el.sub, { opacity: 1, y: 0, duration: 1, ease: ease.expo }, T0 + 0.45);
          tl.to(el.ctas, { opacity: 1, y: 0, duration: 1, ease: ease.expo }, T0 + 0.6);
          tl.to(el.panel, { opacity: 1, y: 0, duration: 1.4, ease: ease.expo }, T0 + 0.8);
          revealTw = gsap.to(S, { reveal: 1, grow: 1, duration: reduce ? 0.01 : 2.6, ease: "power3.out", delay: T0 + 0.1 });
          tl.call(() => { userPicked = false; run(0); }, null, T0 + 2.0);
          if (reduce) { tl.progress(1); userPicked = false; run(0); } // progress(1) skips the timeline callbacks
        }

        el.logo.addEventListener("click", () => { const t = ROOT.getBoundingClientRect().top; if (t < 0) scrollTo({ top: scrollY + t }); scrollTarget = scrollSmooth = 0; intro(); });

        // ---------- frame loop ----------
        let last = performance.now();
        function frame(now) {
          const dt = Math.min(0.05, (now - last) / 1000); last = now;
          clock += dt;
          // smoothed scroll (Lenis-like): the scene and the panel scale follow this, native scroll moves the DOM
          scrollSmooth += (scrollTarget - scrollSmooth) * (1 - Math.exp(-dt / 0.12));
          const vhP = scrollSmooth / innerHeight;
          applyScroll(vhP);
          S.spin = (S.spin + dt / 8.3 * (reduce ? 0.25 : 1)) % 1;
          S.flare *= Math.exp(-dt * 1.6);
          S.lamp += (S.lampTarget - S.lamp) * (1 - Math.exp(-dt / 0.25));
          if (field) {
            field.setPose(poseAt(vhP));
            field.render(clock, dt, S);
          }
          requestAnimationFrame(frame);
        }

        renderChips();
        measure();
        buildKeys();
        let rzT = 0;
        addEventListener("resize", () => { clearTimeout(rzT); rzT = setTimeout(() => { measure(); build(RUNS[runIndex]); run(runIndex); buildKeys(); }, 200); });
        // fonts change line wraps: measure again once they are in
        document.fonts?.ready.then(() => { const t = runToken; measure(); if (reduce) run(runIndex); else if (t === runToken) build(RUNS[runIndex]); buildKeys(); });
        addEventListener("load", buildKeys);
        intro();
        requestAnimationFrame(frame);
      }
  ]
  modules.forEach((m) => m().catch((e) => console.error('[ResearchAgentHeaderFootnote] ' + ((e && e.stack) || e))))

  return () => {
    alive = false
    timers.forEach((id) => { G.clearTimeout(id); G.clearInterval(id) })
    cleanups.forEach((f) => f())
    rootEl.querySelectorAll('canvas').forEach((c) => {
      try { (c.getContext('webgl2') || c.getContext('webgl'))?.getExtension('WEBGL_lose_context')?.loseContext() } catch (_) {}
    })
  }
}
