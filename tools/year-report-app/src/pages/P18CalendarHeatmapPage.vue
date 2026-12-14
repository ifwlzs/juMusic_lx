<template>
  <ReportPageShell :page="page">
    <div class="stats-layout listening-calendar">
      <div class="hero-copy">
        <p class="hero-tag">Listening calendar</p>
        <h2 class="hero-title">{{ page.title }}</h2>
      </div>
      <div class="hero-fact-row">
        <span class="hero-fact-chip">活跃 {{ page.payload.active_day_total || 0 }} 天</span>
        <span class="hero-fact-chip">最长连续 {{ page.payload.longest_streak_day_total || 0 }} 天</span>
      </div>

      <div class="calendar-heatmap calendar-heatmap--months">
        <div class="listening-calendar-meta">
          <div class="listening-calendar-weekdays" aria-label="星期一至星期日">
            <span v-for="day in weekdays" :key="day" class="calendar-weekday-label">{{ day }}</span>
          </div>
          <div class="listening-calendar-legend" aria-label="播放次数从零到多">
            <span>0</span>
            <i v-for="level in 5" :key="level" :class="`calendar-heatmap-cell--${level - 1}`" aria-hidden="true"></i>
            <span>多</span>
          </div>
        </div>
        <div class="listening-calendar-grid">
          <section v-for="month in months" :key="month.number" class="listening-calendar-month">
            <h3 class="calendar-month-label">{{ month.number }}月</h3>
            <div class="listening-calendar-days">
              <span v-for="gap in month.offset" :key="`gap-${gap}`" aria-hidden="true"></span>
              <span
                v-for="day in month.days"
                :key="day.date"
                class="calendar-heatmap-cell"
                :class="`calendar-heatmap-cell--${day.intensity || 0}`"
                :title="`${day.date} · ${day.play_total || 0} 次`"
              ></span>
            </div>
          </section>
        </div>
      </div>
    </div>
  </ReportPageShell>
</template>

<script setup>
import { computed } from 'vue'
import ReportPageShell from '@/components/ReportPageShell.vue'

const props = defineProps({ page: { type: Object, required: true } })
const weekdays = ['一', '二', '三', '四', '五', '六', '日']

const months = computed(() => {
  const payload = props.page.payload
  const cells = payload.heatmap_cells?.length
    ? payload.heatmap_cells
    : (payload.heatmap_columns || []).flatMap((column) => column.cells || [])
  const year = Number(props.page.year) || Number(cells.find((cell) => cell.in_year !== false)?.date?.slice(0, 4))
  if (!year) return []

  const byDate = new Map(cells.filter((cell) => cell.in_year !== false).map((cell) => [cell.date, cell]))
  return Array.from({ length: 12 }, (_, index) => ({
    number: index + 1,
    offset: (new Date(Date.UTC(year, index, 1)).getUTCDay() + 6) % 7,
    days: Array.from({ length: new Date(Date.UTC(year, index + 1, 0)).getUTCDate() }, (_, day) => {
      const date = `${year}-${String(index + 1).padStart(2, '0')}-${String(day + 1).padStart(2, '0')}`
      return byDate.get(date) || { date, play_total: 0, intensity: 0 }
    }),
  }))
})
</script>

<style scoped>
.listening-calendar { gap: 14px; }
.calendar-heatmap--months { gap: 10px; padding: 10px 0 0; border: 0; border-top: 1px solid #d4ded7; background: none; box-shadow: none; }
.listening-calendar-meta { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.listening-calendar-weekdays, .listening-calendar-legend { display: flex; align-items: center; gap: 4px; color: var(--report-text-muted); font-size: 11px; }
.calendar-weekday-label { color: inherit; }
.listening-calendar-legend i { display: block; width: 9px; height: 9px; border-radius: 2px; }
.listening-calendar-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 10px; }
.listening-calendar-month { min-width: 0; padding-top: 5px; border-top: 1px solid #d4ded7; }
.calendar-month-label { margin: 0 0 4px; color: var(--report-text); font-size: 13px; font-weight: 700; }
.listening-calendar-days {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  grid-template-rows: repeat(6, auto);
  max-width: 88px;
  gap: 2px;
}
.listening-calendar-days > span { display: block; aspect-ratio: 1; border-radius: 2px; }
.calendar-heatmap-cell--0 { background: #dce6e1; }
.calendar-heatmap-cell--1 { background: #badaca; }
.calendar-heatmap-cell--2 { background: #82bd9f; }
.calendar-heatmap-cell--3 { background: #469875; }
.calendar-heatmap-cell--4 { background: #206449; }
</style>
