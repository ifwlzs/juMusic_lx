<template>
  <ReportPageShell :page="page">
    <div class="concert-timeline">
      <h2 class="hero-title">年度现场回忆</h2>

      <dl class="concert-timeline__stats">
        <div class="concert-timeline__stat">
          <dt>已参加场次</dt>
          <dd><strong>{{ page.payload?.attended_count ?? 0 }}</strong> 场</dd>
        </div>
        <div class="concert-timeline__stat">
          <dt>到访城市</dt>
          <dd><strong>{{ page.payload?.attended_city_count ?? 0 }}</strong> 城</dd>
        </div>
      </dl>

      <ol v-if="events.length" class="concert-timeline__list" role="list" aria-label="演出时间线">
        <li
          v-for="event in events"
          :key="event.event_key"
          class="concert-timeline__entry"
          :class="{ 'concert-timeline__entry--planned': event.event_status === 'planned' }"
        >
          <article class="concert-timeline__card">
            <div class="concert-timeline__card-header">
              <time :datetime="event.event_datetime.replace(' ', 'T')">{{ event.event_datetime }}</time>
              <span class="concert-timeline__badge">{{ statusLabels[event.event_status] }}</span>
            </div>
            <h3>{{ event.event_name }}</h3>
            <p>{{ event.city }} · {{ event.venue }}</p>
          </article>
        </li>
      </ol>

      <p v-else class="concert-timeline__empty">这一年还没有演出记录。</p>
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

const statusLabels = {
  attended: '已参加',
  planned: '计划中',
}

const events = computed(() => (props.page.payload?.events ?? [])
  .filter((event) => event.event_status === 'attended' || event.event_status === 'planned')
  // 固定格式的本地时间可直接排序，避免浏览器所在时区改变演出时间。
  .sort((first, second) => first.event_datetime.localeCompare(second.event_datetime)))
</script>

<style scoped>
.concert-timeline {
  display: grid;
  align-content: start;
  gap: 14px;
  width: 100%;
  min-width: 0;
}

.concert-timeline__stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin: 0;
}

.concert-timeline__stat,
.concert-timeline__card {
  border: 1px solid rgba(115, 54, 99, 0.12);
  background: rgba(255, 255, 255, 0.76);
}

.concert-timeline__stat {
  padding: 8px 12px;
  border-radius: 16px;
}

.concert-timeline__stat dt {
  font-size: 12px;
  color: var(--report-text-muted);
}

.concert-timeline__stat dd {
  margin: 2px 0 0;
  color: var(--page-accent-strong);
  font-size: 12px;
}

.concert-timeline__stat strong {
  font-size: 24px;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.concert-timeline__list {
  --timeline-gap: 8px;
  --marker-center: 17px;
  display: grid;
  gap: var(--timeline-gap);
  margin: 0;
  padding: 0;
  list-style: none;
}

.concert-timeline__entry {
  --event-marker: var(--page-accent);
  --event-badge-text: var(--page-accent-strong);
  --event-badge-bg: var(--page-accent-soft);
  position: relative;
  min-width: 0;
  padding-left: 16px;
}

.concert-timeline__entry--planned {
  --event-marker: #A66A2F;
  --event-badge-text: #764615;
  --event-badge-bg: #FAEBD5;
}

.concert-timeline__entry:not(:last-child)::after {
  position: absolute;
  top: var(--marker-center);
  bottom: calc(0px - var(--timeline-gap) - var(--marker-center));
  left: 4px;
  width: 1px;
  background: rgba(115, 54, 99, 0.24);
  content: '';
}

.concert-timeline__entry::before {
  position: absolute;
  z-index: 1;
  top: calc(var(--marker-center) - 4px);
  left: 0;
  box-sizing: border-box;
  width: 9px;
  height: 9px;
  border: 2px solid var(--event-marker);
  border-radius: 50%;
  background: var(--event-marker);
  content: '';
}

.concert-timeline__entry--planned::before {
  background: var(--page-background-end);
}

.concert-timeline__card {
  display: grid;
  gap: 3px;
  padding: 8px 11px;
  border-radius: 14px;
}

.concert-timeline__card-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px 8px;
}

.concert-timeline__card time {
  color: var(--report-text-muted);
  font-size: 12px;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
}

.concert-timeline__badge {
  padding: 2px 7px;
  border-radius: 999px;
  background: var(--event-badge-bg);
  color: var(--event-badge-text);
  font-size: 11px;
  font-weight: 600;
  line-height: 1.4;
  white-space: nowrap;
}

.concert-timeline__card h3,
.concert-timeline__card p {
  margin: 0;
  overflow-wrap: anywhere;
}

.concert-timeline__card h3 {
  font-size: 15px;
  line-height: 1.35;
}

.concert-timeline__card p,
.concert-timeline__empty {
  color: var(--report-text-muted);
  font-size: 12px;
  line-height: 1.45;
}

.concert-timeline__empty {
  margin: 0;
  padding: 24px 12px;
  border: 1px dashed rgba(115, 54, 99, 0.25);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.56);
  text-align: center;
}
</style>
