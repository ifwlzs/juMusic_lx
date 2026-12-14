<template>
  <ReportPageShell :page="page">
    <div class="season-favorite">
      <div class="hero-copy">
        <p class="hero-tag">Seasonal favorite</p>
        <h2 class="hero-title">{{ page.title }}</h2>
      </div>

      <div v-if="favorite" class="season-spotlight">
        <p class="season-rank">本季播放第一</p>
        <h3 class="season-track">{{ favorite.track_title }}</h3>
        <p class="season-artist">{{ favorite.artist_display || '未知歌手' }}</p>

        <dl class="season-stats">
          <div><dt>播放次数</dt><dd>{{ favorite.play_count || 0 }} <small>次</small></dd></div>
          <div><dt>收听时长</dt><dd>{{ formatMinutes(favorite.listened_sec) }} <small>分钟</small></dd></div>
        </dl>
      </div>
      <p v-else class="hero-subtitle">这一季还没有播放记录。</p>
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
const favorite = computed(() => props.page.payload.favorite_track)

function formatMinutes(listenedSeconds) {
  return Math.max(0, Math.round(Number(listenedSeconds || 0) / 60))
}
</script>

<style scoped>
.season-favorite { display: flex; flex-direction: column; gap: 24px; width: 100%; min-width: 0; }
.season-spotlight { margin-block: auto; padding-block: 24px; border-block: 1px solid rgba(71, 85, 105, .25); }
.season-rank { margin: 0; font-size: 13px; font-weight: 700; color: var(--report-text-muted); }
.season-track { margin: 14px 0 8px; font-size: 36px; line-height: 1.12; overflow-wrap: anywhere; }
.season-artist { margin: 0; color: var(--report-text-muted); font-size: 16px; overflow-wrap: anywhere; }
.season-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 30px 0 0; }
.season-stats dt { color: var(--report-text-muted); font-size: 13px; }
.season-stats dd { margin: 4px 0 0; font-size: 25px; font-variant-numeric: tabular-nums; font-weight: 800; }
.season-stats small { font-size: 12px; font-weight: 500; }
</style>
