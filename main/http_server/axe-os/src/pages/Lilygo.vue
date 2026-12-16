<script setup lang="ts">
import { computed, onUnmounted, ref } from "vue";

type Align = "left" | "right" | "center";
type Tone = "cyan" | "yellow" | "white" | "pink" | "muted";

type Mark = {
  text: string;
  align: Align;
  x: number;
  y: number;
  size: number;
  tone: Tone;
  wrap?: boolean;
};

const facts = [
  "Only 21 Million",
  "Decentralized",
  "Proof of Work",
  "Halving every\n210,000 blocks",
  "A block every\n10 minutes",
  "Genesis block\n3 Jan 2009",
  "190 Proof Whiskey\nRPM Bath Water",
];

const time = ref("--:--");
const date = ref("");
const fact = ref(0);
const pageId = ref("mining");

const tick = () => {
  const now = new Date();
  time.value = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
  date.value = now.toLocaleDateString([], { weekday: "short", day: "2-digit", month: "short" });
};
tick();
const clockTimer = window.setInterval(tick, 1000);
const factTimer = window.setInterval(() => {
  if (pageId.value === "bath") {
    fact.value = (fact.value + 1) % facts.length;
  }
}, 6000);
onUnmounted(() => {
  window.clearInterval(clockTimer);
  window.clearInterval(factTimer);
});

const pages = computed(() => [
  { id: "init", label: "Boot", art: "/lilygo/initscreen2.png?v=fafo4", marks: [] as Mark[] },
  {
    id: "portal",
    label: "Portal",
    art: "/lilygo/portalscreen.png?v=fafo4",
    marks: [{ text: "FAFO-BC04", align: "left" as Align, x: 16, y: 43, size: 14, tone: "cyan" as Tone }],
  },
  {
    id: "splash",
    label: "Splash",
    art: "/lilygo/splashscreen2.png?v=fafo4",
    marks: [
      { text: "connecting", align: "left" as Align, x: 176, y: -17, size: 13, tone: "cyan" as Tone },
      { text: "shop-wifi", align: "left" as Align, x: 176, y: 43, size: 13, tone: "white" as Tone },
    ],
  },
  {
    id: "coin",
    label: "Coin",
    art: "/lilygo/btcscreen.png?v=fafo4",
    marks: [
      { text: "612", align: "right" as Align, x: -20, y: -21, size: 18, tone: "cyan" as Tone },
      { text: "48", align: "right" as Align, x: -20, y: 47, size: 18, tone: "white" as Tone },
      { text: "$97,420", align: "left" as Align, x: 16, y: 15, size: 20, tone: "yellow" as Tone },
    ],
  },
  {
    id: "mining",
    label: "Mining",
    art: "/lilygo/miningscreen2.png?v=fafo4",
    marks: [
      { text: "612", align: "right" as Align, x: -152, y: -43, size: 26, tone: "cyan" as Tone },
      { text: "29.80", align: "left" as Align, x: 168, y: -22, size: 12, tone: "yellow" as Tone },
      { text: "BC04", align: "right" as Align, x: -8, y: -49, size: 15, tone: "yellow" as Tone },
      { text: "BM1370", align: "right" as Align, x: -8, y: -31, size: 11, tone: "cyan" as Tone },
      { text: "4800", align: "left" as Align, x: 46, y: 1, size: 14, tone: "cyan" as Tone },
      { text: "48", align: "left" as Align, x: 46, y: 24, size: 16, tone: "white" as Tone },
      { text: "1d 2h", align: "left" as Align, x: 46, y: 47, size: 12, tone: "white" as Tone },
      { text: "22M", align: "left" as Align, x: 46, y: 70, size: 14, tone: "white" as Tone },
      { text: "12.10V", align: "right" as Align, x: -8, y: 1, size: 13, tone: "white" as Tone },
      { text: "4800mV", align: "right" as Align, x: -8, y: 24, size: 13, tone: "white" as Tone },
      { text: "2200mA", align: "right" as Align, x: -8, y: 47, size: 13, tone: "white" as Tone },
      { text: "18.4W", align: "right" as Align, x: -8, y: 70, size: 13, tone: "white" as Tone },
      { text: "192.168.1.20", align: "right" as Align, x: -8, y: -73, size: 10, tone: "cyan" as Tone },
    ],
  },
  {
    id: "settings",
    label: "Settings",
    art: "/lilygo/settingsscreen2.png?v=fafo4",
    marks: [
      { text: "4800mV", align: "left" as Align, x: 58, y: -44, size: 13, tone: "white" as Tone },
      { text: "820Mhz", align: "left" as Align, x: 58, y: -26, size: 13, tone: "white" as Tone },
      { text: "AUTO", align: "left" as Align, x: 58, y: -8, size: 13, tone: "cyan" as Tone },
      { text: "22M", align: "left" as Align, x: 58, y: 10, size: 13, tone: "white" as Tone },
      { text: "612", align: "left" as Align, x: 16, y: 55, size: 20, tone: "cyan" as Tone },
      { text: "192.168.1.20", align: "right" as Align, x: -8, y: -70, size: 10, tone: "cyan" as Tone },
      { text: "ckpool", align: "left" as Align, x: 228, y: -22, size: 12, tone: "white" as Tone },
      { text: "3333", align: "left" as Align, x: 228, y: 2, size: 12, tone: "white" as Tone },
      { text: "148", align: "left" as Align, x: 228, y: 26, size: 12, tone: "white" as Tone },
      { text: "99.32", align: "left" as Align, x: 214, y: 56, size: 14, tone: "yellow" as Tone },
    ],
  },
  {
    id: "network",
    label: "Network",
    art: "/lilygo/netstats.png?v=fafo4",
    marks: [
      { text: "$97,420", align: "center" as Align, x: 0, y: -16, size: 26, tone: "yellow" as Tone },
      { text: "880241", align: "center" as Align, x: -79, y: 40, size: 16, tone: "cyan" as Tone },
      { text: "650 EH/s", align: "center" as Align, x: 78, y: 40, size: 16, tone: "white" as Tone },
    ],
  },
  {
    id: "clock",
    label: "Clock",
    art: "/lilygo/clockscreen.png?v=fafo4",
    marks: [
      { text: time.value, align: "center" as Align, x: 0, y: -8, size: 28, tone: "cyan" as Tone },
      { text: date.value, align: "center" as Align, x: 0, y: 20, size: 14, tone: "muted" as Tone },
      { text: "0.61 TH/s", align: "center" as Align, x: 90, y: 58, size: 12, tone: "yellow" as Tone },
    ],
  },
  {
    id: "bath",
    label: "Bathwater",
    art: "/lilygo/bathwater.png?v=fafo4",
    marks: [{ text: facts[fact.value], align: "center" as Align, x: 50, y: 4, size: 16, tone: "white" as Tone, wrap: true }],
  },
]);

const page = computed(() => pages.value.find((item) => item.id === pageId.value) ?? pages.value[4]);
const buttonOrder = ["coin", "mining", "network", "clock", "bath"];

const next = () => {
  const at = buttonOrder.indexOf(pageId.value);
  pageId.value = at === -1 ? "mining" : buttonOrder[(at + 1) % buttonOrder.length];
};

const place = (mark: Mark) => ({
  left: mark.align === "left"
    ? `${(mark.x / 320) * 100}%`
    : mark.align === "right"
      ? `${((320 + mark.x) / 320) * 100}%`
      : `${((160 + mark.x) / 320) * 100}%`,
  top: `${((85 + mark.y) / 170) * 100}%`,
  fontSize: `${(mark.size / 320) * 100}cqw`,
});
</script>

<template>
  <section class="lily">
    <div class="lcd">
      <img class="art" :src="page.art" alt="" />
      <span
        v-for="(mark, index) in page.marks"
        :key="index"
        class="mark"
        :class="[`mark-${mark.align}`, `tone-${mark.tone}`, { wrap: mark.wrap }]"
        :style="place(mark)"
      >{{ mark.text }}</span>
    </div>
    <div class="controls">
      <button
        v-for="item in pages"
        :key="item.id"
        type="button"
        :data-on="item.id === page.id"
        @click="pageId = item.id"
      >{{ item.label }}</button>
      <button class="next" type="button" @click="next">Next</button>
    </div>
  </section>
</template>

<style scoped lang="scss">
.lily {
  width: min(100%, 960px);
  margin: 0 auto;
}

.lcd {
  container-type: inline-size;
  position: relative;
  width: 100%;
  aspect-ratio: 320 / 170;
  overflow: hidden;
  border-radius: 6px;
  background: #061018;
  box-shadow:
    0 0 0 1px rgba(0, 229, 255, 0.55),
    0 0 24px rgba(0, 229, 255, 0.18),
    0 0 28px rgba(255, 43, 214, 0.16);
}

.art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: fill;
  pointer-events: none;
  user-select: none;
}

.mark {
  position: absolute;
  line-height: 1;
  font-weight: 700;
  white-space: nowrap;
  font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
}

.mark-left { transform: translateY(-50%); }
.mark-right { transform: translate(-100%, -50%); }
.mark-center { transform: translate(-50%, -50%); text-align: center; }
.wrap { white-space: pre-line; width: 61%; }

.tone-cyan { color: #00e5ff; text-shadow: 0 0 8px rgba(0, 229, 255, 0.45); }
.tone-yellow { color: #ffe14a; text-shadow: 0 0 8px rgba(255, 225, 74, 0.35); }
.tone-white { color: #f4f7fb; }
.tone-pink { color: #ff2bd6; }
.tone-muted { color: #8ca0b8; }

.controls {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.9rem;
}

.controls button {
  border: 1px solid var(--surface-border, #3a2458);
  background: transparent;
  color: var(--text-color, #e7f7ff);
  border-radius: 999px;
  padding: 0.45rem 0.8rem;
  font-size: 0.85rem;
}

.controls button[data-on="true"] {
  background: var(--primary-color, #00e5ff);
  color: #041016;
  border-color: var(--primary-color, #00e5ff);
}

.next {
  margin-left: auto;
  background: #ffb81c !important;
  color: #1a1200 !important;
  border-color: #ffb81c !important;
  font-weight: 700;
}
</style>
