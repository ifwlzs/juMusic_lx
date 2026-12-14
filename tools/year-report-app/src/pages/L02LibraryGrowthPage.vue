<template>
  <ReportPageShell :page="page">
    <div class="stats-layout stats-layout--dense">
      <div class="hero-copy">
        <p class="hero-tag">Library growth</p>
        <h2 class="hero-title">{{ page.title }}</h2>
        <p class="hero-subtitle">{{ page.year }} 年收进曲库的新声音</p>
      </div>

      <section class="metric-grid metric-grid--three metric-grid--compact-cards">
        <article class="metric-card metric-card--glass">
          <p class="metric-label">新增歌曲</p>
          <strong class="metric-value">{{ growthMetrics.new_track_total ?? 0 }}</strong>
        </article>
        <article class="metric-card metric-card--glass">
          <p class="metric-label">新增歌手</p>
          <strong class="metric-value">{{ growthMetrics.new_artist_total ?? 0 }}</strong>
        </article>
        <article class="metric-card metric-card--glass">
          <p class="metric-label">新增专辑</p>
          <strong class="metric-value">{{ growthMetrics.new_album_total ?? 0 }}</strong>
        </article>
      </section>

      <section class="library-growth">
        <header class="panel-header">
          <h3>每月新增</h3>
          <span>歌曲 · 歌手 · 专辑</span>
        </header>
        <ol class="library-growth-grid">
          <li v-for="item in monthlyGrowth" :key="item.month" class="library-growth-month">
            <div class="library-growth-count">
              <b>{{ item.month }}月</b>
              <strong>{{ item.new_track_total ?? '—' }} <small>首</small></strong>
            </div>
            <span class="library-growth-track" aria-hidden="true">
              <span :style="{ width: `${item.width}%` }"></span>
            </span>
            <small class="library-growth-meta">歌手 {{ item.new_artist_total ?? '—' }} · 专辑 {{ item.new_album_total ?? '—' }}</small>
          </li>
        </ol>
        <p v-if="!hasMonthlyData" class="library-growth-note">新增记录缺少月份信息。</p>
      </section>
    </div>
  </ReportPageShell>
</template>

<script setup>
import { computed } from 'vue'
import ReportPageShell from '@/components/ReportPageShell.vue'

const props = defineProps({
  page: {
    type: Object,
    required: true,
  },
})

const growthMetrics = computed(() => props.page?.payload?.growth_metrics || {})
const monthlyRows = computed(() => props.page.payload.monthly_growth || [])
const hasMonthlyData = computed(() => monthlyRows.value.length > 0 || !growthMetrics.value.new_track_total)
const monthlyGrowth = computed(() => {
  const byMonth = new Map(monthlyRows.value.map((item) => [Number(item.month), item]))
  const max = Math.max(1, ...monthlyRows.value.map((item) => Number(item.new_track_total) || 0))
  const empty = hasMonthlyData.value ? 0 : null
  return Array.from({ length: 12 }, (_, index) => {
    const month = index + 1
    const item = byMonth.get(month)
    return {
      new_track_total: empty, new_artist_total: empty, new_album_total: empty, ...item,
      month, width: (item?.new_track_total || 0) / max * 100,
    }
  })
})
</script>

<style scoped>
.library-growth { min-width: 0; }
.library-growth-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
  padding: 0;
  margin: 8px 0 0;
  list-style: none;
}
.library-growth-month {
  display: grid;
  gap: 5px;
  padding: 8px 0;
  border-top: 1px solid rgba(71, 85, 105, .18);
  font-variant-numeric: tabular-nums;
}
.library-growth-count { display: flex; justify-content: space-between; gap: 3px; align-items: baseline; font-size: 13px; }
.library-growth-count strong { font-size: 15px; }
.library-growth-meta, .library-growth-note, .library-growth-count small { color: var(--report-text-muted); font-size: 11px; }
.library-growth-track { display: block; height: 3px; background: rgba(71, 85, 105, .13); border-radius: 4px; }
.library-growth-track span { display: block; height: 100%; background: var(--page-accent, #3b8177); border-radius: inherit; }
</style>
