<template>
  <svg
    class="synaxe-logo"
    :width="size"
    :height="size"
    viewBox="0 0 32 32"
    role="img"
    aria-label="SynAxe OS"
  >
    <rect width="32" height="32" rx="7" fill="#07080d"/>
    <rect x="1.25" y="1.25" width="29.5" height="29.5" rx="6" fill="none" stroke="#ffe14a" stroke-width="1.25"/>
    <path d="M17.2 6.2 L26.4 8.4 C28.2 12.2 27.2 17.6 22.4 18.8 L17.2 14.6 Z" fill="#ff2ea6"/>
    <path d="M26.2 8.8 C27.6 12.2 26.8 16.6 22.6 18.2" fill="none" stroke="#ffe14a" stroke-width="1"/>
    <rect x="8.2" y="9.2" width="6.2" height="4.2" fill="#22f0ff"/>
    <rect x="14.4" y="11.6" width="3.2" height="14.6" fill="#22f0ff"/>
  </svg>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ size?: number }>(), { size: 22 });
</script>

<style scoped>
.synaxe-logo {
  display: block;
  flex: 0 0 auto;
}
</style>
