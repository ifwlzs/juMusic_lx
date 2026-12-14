<template>
  <ReportPageShell :page="displayPage">
    <div class="hero-layout">
      <div class="hero-copy">
        <p class="hero-tag">Cover colors</p>
        <h2 class="hero-title">{{ page.title }}</h2>
        <p class="hero-subtitle">相近的封面颜色归为一组，色块越大，歌曲越多。</p>
      </div>

      <div class="hero-fact-row">
        <span class="hero-fact-chip">已统计 {{ page.payload.cover_color_summary?.counted_track_total || 0 }} 首</span>
        <span class="hero-fact-chip">缺失 {{ page.payload.cover_color_summary?.excluded_track_total || 0 }} 首</span>
      </div>

      <div class="cover-color-treemap cover-color-treemap--compact">
        <div
          ref="chartRef"
          class="cover-color-treemap-chart cover-color-treemap-chart--bounded"
          data-testid="p11-treemap-chart"
          aria-label="年度封面主色矩形树图"
        ></div>

        <p v-if="legendItems.length" class="cover-color-legend-caption">
          {{ groupedItems.length ? '主要色调' : '封面主色' }}
          <span v-if="groupedItems.length">{{ groupedItems.length }} 组 · 占比按歌曲数</span>
        </p>
        <div class="cover-color-legend">
          <article
            v-for="item in legendItems"
            :key="item.is_other_bucket ? 'other-colors' : item.color_hex"
            class="cover-color-legend-item"
          >
            <span
              class="cover-color-legend-swatch"
              :class="{ 'cover-color-legend-swatch--aggregate': item.is_other_bucket }"
              :style="{ backgroundColor: getBucketColor(item) }"
            ></span>
            <div class="cover-color-legend-copy">
              <div class="cover-color-legend-heading">
                <strong>{{ item.tone_label || '色块' }}</strong>
                <span>{{ buildShareLabel(item) }}</span>
              </div>
              <p
                class="cover-color-legend-track cover-color-legend-track--truncate"
                :title="buildRepresentativeLabel(item)"
              >
                {{ buildRepresentativeLabel(item) }}
              </p>
            </div>
          </article>
        </div>
      </div>
    </div>
  </ReportPageShell>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import ReportPageShell from '@/components/ReportPageShell.vue'

const props = defineProps({
  page: {
    type: Object,
    required: true,
  },
})

const chartRef = ref(null)
let chartInstance = null

const colorItems = computed(() => props.page.payload.cover_color_summary?.top_colors || [])
const groupedItems = computed(() => groupNearColors(props.page.payload.cover_color_summary?.treemap_colors || []))
const treemapItems = computed(() => groupedItems.value.length ? groupedItems.value : colorItems.value)
const displayPage = computed(() => {
  const dominant = groupedItems.value[0]
  if (!dominant) return props.page
  return {
    ...props.page,
    summary_text: `最常见的色调是${dominant.tone_label}，${dominant.track_count} 首，占 ${buildShareLabel(dominant)}。`,
  }
})

function groupNearColors(exactColors) {
  // 先按 RGB 色域分组，再把小于 1.5% 的碎色并入最接近的主色块。
  const bins = new Map()
  for (const item of exactColors) {
    const color = item.color_hex
    const count = Number(item.track_count)
    if (!/^#[\da-f]{6}$/i.test(color) || !Number.isFinite(count) || count <= 0 || item.is_other_bucket) continue
    const rgb = [1, 3, 5].map((offset) => Number.parseInt(color.slice(offset, offset + 2), 16))
    const key = rgb.map((channel) => Math.floor(channel / 64)).join(',')
    if (!bins.has(key)) bins.set(key, { track_count: 0, weighted: [0, 0, 0], representative: item })
    const bin = bins.get(key)
    bin.track_count += count
    rgb.forEach((channel, index) => { bin.weighted[index] += channel * count })
    if (count > Number(bin.representative.track_count)) bin.representative = item
  }

  const ranked = [...bins.values()].sort((a, b) => b.track_count - a.track_count)
  const total = ranked.reduce((sum, bin) => sum + bin.track_count, 0)
  const primary = ranked.filter((bin, index) => index === 0 || bin.track_count / total >= 0.015)
  const center = (bin) => bin.weighted.map((weight) => weight / bin.track_count)
  const centers = primary.map(center)
  for (const small of ranked.slice(primary.length)) {
    const rgb = center(small)
    const distance = (target) => target.reduce((sum, value, i) => sum + (value - rgb[i]) ** 2, 0)
    const nearest = centers.reduce((best, target, i) => distance(target) < distance(centers[best]) ? i : best, 0)
    const bin = primary[nearest]
    bin.track_count += small.track_count
    small.weighted.forEach((weight, i) => { bin.weighted[i] += weight })
    if (Number(small.representative.track_count) > Number(bin.representative.track_count)) {
      bin.representative = small.representative
    }
  }

  return primary.sort((a, b) => b.track_count - a.track_count).map((bin) => {
    const rgb = center(bin).map(Math.round)
    return {
      ...bin.representative,
      track_count: bin.track_count,
      share_ratio: bin.track_count / total,
      color_hex: `#${rgb.map((channel) => channel.toString(16).padStart(2, '0')).join('').toUpperCase()}`,
      tone_label: describeColorGroup(rgb),
    }
  })
}

function describeColorGroup([red, green, blue]) {
  const max = Math.max(red, green, blue)
  const min = Math.min(red, green, blue)
  const lightness = (max + min) / 2
  const range = max - min
  if (lightness < 42) return '近黑'
  if (range < 25) return lightness > 208 ? '灰白' : lightness >= 125 ? '浅灰' : '深灰'
  if (red >= green && green >= blue && max - blue < 70) {
    return lightness >= 165 ? '暖米色' : lightness >= 110 ? '棕褐' : '深棕'
  }
  const hue = ((max === red ? (green - blue) / range : max === green ? 2 + (blue - red) / range : 4 + (red - green) / range) * 60 + 360) % 360
  const label = hue < 15 || hue >= 345 ? '红' : hue < 45 ? '橙' : hue < 70 ? '黄'
    : hue < 155 ? '绿' : hue < 195 ? '青' : hue < 260 ? '蓝' : hue < 300 ? '紫' : '玫红'
  return `${lightness < 90 ? '深' : lightness > 175 ? '浅' : ''}${label}`
}

const legendItems = computed(() => {
  if (groupedItems.value.length) return groupedItems.value.slice(0, 4)
  const items = colorItems.value
  // 图例最多保留 5 条，但如果“其他颜色”被排在后面，也要强制带上，
  // 否则用户会误以为剩余颜色和聚合口径在页面里丢失了。
  if (items.length <= 5) {
    return items.slice(0, 5)
  }

  const otherBucket = items.find((item) => item?.is_other_bucket)
  if (!otherBucket) {
    return items.slice(0, 5)
  }

  const primaryItems = items.filter((item) => !item?.is_other_bucket).slice(0, 4)
  const displayedColors = new Set(primaryItems.map((item) => item.color_hex))
  const omitted = items.filter((item) => !item.is_other_bucket && !displayedColors.has(item.color_hex))
  const track_count = omitted.reduce((total, item) => total + Number(item.track_count || 0), Number(otherBucket.track_count || 0))
  return [...primaryItems, { ...otherBucket, track_count, share_ratio: 0 }]
})

const treemapTotal = computed(() => {
  const explicitTotal = Number(props.page.payload.cover_color_summary?.treemap_total || 0)
  if (explicitTotal > 0) {
    return explicitTotal
  }
  return colorItems.value.reduce((sum, item) => sum + Number(item?.track_count || 0), 0)
})

function getBucketColor(item) {
  // 聚合项使用中性底色与纹理，和真实封面主色区分开。
  return item.is_other_bucket ? '#ebeaf0' : item.color_hex || '#d9deef'
}

function ensureChartInstance() {
  if (!chartRef.value) {
    return null
  }
  if (!chartInstance) {
    // 使用真正 treemap 布局，避免之前 flex 模拟时的边界溢出与挤压问题。
    chartInstance = echarts.init(chartRef.value)
  }
  return chartInstance
}

function renderChart() {
  const instance = ensureChartInstance()
  if (!instance) {
    return
  }
  const data = treemapItems.value
    .filter((item) => Number(item.track_count) > 0)
    .map((item) => ({
      value: Number(item.track_count),
      name: item.tone_label || item.color_hex || '色块',
      shareLabel: buildShareLabel(item),
      itemStyle: {
        color: getBucketColor(item),
        decal: item.is_other_bucket ? {
          symbol: 'rect',
          color: 'rgba(69, 64, 83, 0.22)',
          dashArrayX: [1, 0],
          dashArrayY: [1, 5],
          rotation: Math.PI / 4,
        } : undefined,
      },
    }))

  instance.setOption({
    animation: false,
    tooltip: {
      trigger: 'item',
      renderMode: 'richText',
      confine: true,
      formatter: ({ data: item }) => item ? `${item.name} · ${item.value} 首 · ${item.shareLabel}` : '',
    },
    series: [
      {
        type: 'treemap',
        left: 0,
        top: 0,
        width: '100%',
        height: '100%',
        squareRatio: 1,
        visibleMin: 0,
        roam: false,
        nodeClick: false,
        breadcrumb: {
          show: false,
        },
        sort: 'desc',
        label: {
          show: false,
        },
        upperLabel: {
          show: false,
        },
        itemStyle: {
          borderColor: 'rgba(255, 255, 255, 0.84)',
          borderWidth: 1,
          gapWidth: 2,
          borderRadius: 3,
        },
        colorMappingBy: 'index',
        data,
      },
    ],
  })
}

function buildShareLabel(item) {
  const shareRatio = Number(item?.share_ratio || 0)
  if (shareRatio > 0) {
    return `${(shareRatio * 100).toFixed(1)}%`
  }
  const total = Math.max(treemapTotal.value, 1)
  return `${((Number(item?.track_count || 0) / total) * 100).toFixed(1)}%`
}

function buildRepresentativeLabel(item) {
  if (item?.is_other_bucket) {
    return '其余精确色值（已计入上方树图）'
  }
  const trackTitle = item?.representative_track_title || '代表封面'
  const artistDisplay = item?.representative_artist_display
  return artistDisplay ? `${trackTitle} · ${artistDisplay}` : trackTitle
}

function handleResize() {
  chartInstance?.resize()
}

onMounted(async () => {
  await nextTick()
  renderChart()
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', handleResize)
  }
})

watch(treemapItems, async () => {
  await nextTick()
  renderChart()
}, { deep: true })

onBeforeUnmount(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', handleResize)
  }
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped>
.cover-color-legend-swatch {
  border: 1px solid rgba(44, 38, 55, 0.12);
}

.cover-color-legend-caption {
  display: flex;
  justify-content: space-between;
  gap: 6px;
  margin: 8px 4px 2px;
  color: var(--report-text-muted);
  font-size: 12px;
}
.cover-color-legend-swatch--aggregate {
  background-image: linear-gradient(135deg, transparent 43%, rgba(69, 64, 83, 0.22) 43%, rgba(69, 64, 83, 0.22) 57%, transparent 57%);
  background-size: 6px 6px;
}
</style>
