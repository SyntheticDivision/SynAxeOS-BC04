<script setup lang="ts">
const links = [
  {
    name: "GitHub",
    handle: "SyntheticDivision",
    href: "https://github.com/SyntheticDivision",
    note: "Code, issues, and the SynAxe OS repo.",
  },
  {
    name: "YouTube",
    handle: "@SyntheticDee",
    href: "https://www.youtube.com/@SyntheticDee",
    note: "Teardowns, thermals, and miner tests.",
  },
];
</script>

<template>
  <section class="dev">
    <header class="dev-head">
      <p class="kicker">SynAxe OS</p>
      <h1>Developer</h1>
    </header>
    <div class="cards">
      <a
        v-for="link in links"
        :key="link.name"
        class="card"
        :href="link.href"
        target="_blank"
        rel="noopener noreferrer"
      >
        <span class="name">{{ link.name }}</span>
        <span class="handle">{{ link.handle }}</span>
        <span class="note">{{ link.note }}</span>
        <span class="url">{{ link.href }}</span>
      </a>
    </div>
  </section>
</template>

<style scoped lang="scss">
.dev {
  width: min(100%, 720px);
  margin: 0 auto;
}

.dev-head {
  margin-bottom: 1.25rem;

  h1 {
    margin: 0;
    font-family: "Share Tech Mono", monospace;
    font-size: 1.8rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #f4f7fb;
  }
}

.kicker {
  margin: 0 0 0.25rem;
  color: #ff2bd6;
  font-family: "Share Tech Mono", monospace;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  font-size: 0.75rem;
}

.cards {
  display: grid;
  gap: 1rem;
}

.card {
  display: grid;
  gap: 0.35rem;
  padding: 1.1rem 1.2rem;
  text-decoration: none;
  background: rgba(14, 11, 22, 0.92);
  border: 1px solid rgba(0, 229, 255, 0.35);
  border-radius: 6px;
  box-shadow: 0 0 0 1px rgba(255, 43, 214, 0.08), 0 12px 32px rgba(0, 0, 0, 0.35);

  &:hover {
    border-color: #00e5ff;
    box-shadow: 0 0 18px rgba(0, 229, 255, 0.25);
  }
}

.name {
  color: #ffe14a;
  font-family: "Share Tech Mono", monospace;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.handle {
  color: #f4f7fb;
  font-size: 1.25rem;
  font-weight: 700;
}

.note {
  color: #8ca0b8;
}

.url {
  color: #00e5ff;
  font-family: "Share Tech Mono", monospace;
  font-size: 0.85rem;
  word-break: break-all;
}
</style>
