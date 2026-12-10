<template>
  <div class="restocking">
    <div class="page-header">
      <h1>{{ t('restocking.title') }}</h1>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('restocking.loading') }}</div>
    <div v-else-if="error && !loaded" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <label class="budget-label" for="budget-slider">{{ t('restocking.budget') }}</label>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          :max="sliderMax"
          step="500"
          class="budget-slider"
          @input="onBudgetInput"
        />
        <span class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</span>
        <p class="help-text">{{ t('restocking.helpText') }}</p>
        <p v-if="recalculating" class="help-text recalculating">{{ t('restocking.recalculating') }}</p>
      </div>

      <div v-if="error" class="banner error-banner">{{ error }}</div>

      <div v-if="confirmation" class="banner success-banner">
        <span>
          {{ t('restocking.success', {
            number: confirmation.order_number,
            total: formatCurrency(confirmation.total_cost, currentCurrency),
            date: formatDate(confirmation.expected_delivery)
          }) }}
        </span>
        <router-link to="/orders" class="banner-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="banner error-banner">{{ submitError }}</div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.stats.selectedTotal') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(selectedTotal, currentCurrency, 2) }}</div>
        </div>
        <div :class="['stat-card', remainingBudget < 0 ? 'danger' : 'success']">
          <div class="stat-label">{{ t('restocking.stats.remainingBudget') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(remainingBudget, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.leadTime') }}</div>
          <div class="stat-value">{{ orderLeadTime === null ? '-' : t('restocking.daysShort', { days: orderLeadTime }) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.selectedItems') }}</div>
          <div class="stat-value">{{ orderLines.length }}</div>
        </div>
      </div>

      <div v-if="overBudget" class="banner error-banner">
        {{ t('restocking.overBudget', {
          total: formatCurrencyWithDecimals(selectedTotal, currentCurrency, 2),
          budget: formatCurrencyWithDecimals(budget, currentCurrency, 2)
        }) }}
      </div>

      <div class="card">
        <div class="card-header">
          <h2 class="card-title">{{ t('restocking.title') }}</h2>
          <button class="place-order-btn" :disabled="!canSubmit" @click="placeOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in lines" :key="line.sku">
                <td><input v-model="line.selected" type="checkbox" /></td>
                <td>
                  <strong>{{ translateProductName(line.name) }}</strong>
                  <div class="sku">{{ line.sku }}</div>
                </td>
                <td>{{ line.category }}</td>
                <td>
                  <span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span>
                </td>
                <td>
                  <input
                    v-model.number="line.quantity"
                    type="number"
                    min="0"
                    step="1"
                    :class="['qty-input', { invalid: isInvalidQuantity(line) }]"
                  />
                </td>
                <td>{{ formatCurrencyWithDecimals(line.unit_cost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrency(lineCost(line), currentCurrency) }}</strong></td>
                <td>{{ t('restocking.daysShort', { days: line.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const DEFAULT_BUDGET = 25000
const SLIDER_STEP_ROUNDING = 1000
const DEBOUNCE_MS = 300

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const budget = ref(DEFAULT_BUDGET)
    // Real bound comes from the first response (max_budget); the slider is not
    // rendered before that, so the default budget is a safe placeholder.
    const sliderMax = ref(DEFAULT_BUDGET)
    // True once a first load succeeded: only the initial load may replace the page with an error.
    const loaded = ref(false)
    // Set as soon as the slider moves (before the debounce fires) until the latest request settles.
    const recalculating = ref(false)
    // True when the last reload failed: the lines no longer match the displayed budget.
    const linesStale = ref(false)
    const lines = ref([])
    const submitting = ref(false)
    const submitError = ref(null)
    const confirmation = ref(null)

    let debounceTimer = null
    // Only the latest response may update the table: a slow earlier request
    // must not overwrite the result of a more recent budget.
    let requestSeq = 0

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      try {
        error.value = null
        const data = await api.getRestockingRecommendations(budget.value)
        if (seq !== requestSeq) return

        // The max budget is only known from the server, so the slider bound
        // is set from the first response (rounded up to the next 1000).
        sliderMax.value = Math.ceil(data.max_budget / SLIDER_STEP_ROUNDING) * SLIDER_STEP_ROUNDING

        // Keep slider and value consistent if the server-side max is below the current budget.
        if (budget.value > sliderMax.value) budget.value = sliderMax.value

        // Rebuilding the lines on purpose: a new recommendation replaces manual edits.
        lines.value = data.items.map(item => ({
          ...item,
          selected: item.recommended_quantity > 0,
          quantity: item.recommended_quantity
        }))
        loaded.value = true
        linesStale.value = false
      } catch (err) {
        if (seq !== requestSeq) return
        error.value = t('restocking.loadError') + ': ' + err.message
        linesStale.value = true
        console.error('Failed to load recommendations:', err)
      } finally {
        if (seq === requestSeq) {
          loading.value = false
          recalculating.value = false
        }
      }
    }

    // Debounce so dragging the slider does not fire one request per step.
    const onBudgetInput = () => {
      recalculating.value = true
      // Invalidate any in-flight request now: its response is for an outdated budget
      // and must not clear the recalculating state or overwrite the table.
      requestSeq++
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    }

    const lineCost = (line) => {
      const qty = Number(line.quantity)
      return Number.isFinite(qty) && qty > 0 ? qty * line.unit_cost : 0
    }

    const hasValidQuantity = (line) => Number.isInteger(line.quantity) && line.quantity >= 1

    // A checked line with an unusable quantity is ignored in totals and on submit,
    // so it is flagged visually instead of being dropped silently.
    const isInvalidQuantity = (line) => line.selected && !hasValidQuantity(line)

    // Lines actually ordered: checked and integer quantity >= 1.
    const orderLines = computed(() => lines.value.filter(l => l.selected && hasValidQuantity(l)))

    const selectedTotal = computed(() =>
      orderLines.value.reduce((sum, l) => sum + lineCost(l), 0)
    )

    const remainingBudget = computed(() => budget.value - selectedTotal.value)

    const orderLeadTime = computed(() => {
      if (orderLines.value.length === 0) return null
      return Math.max(...orderLines.value.map(l => l.lead_time_days))
    })

    // Small tolerance for floating point sums of cents.
    const overBudget = computed(() => selectedTotal.value > budget.value + 1e-6)

    // Never submit while the table may not match the budget (pending/failed reload).
    const canSubmit = computed(() =>
      orderLines.value.length > 0 && !overBudget.value && !submitting.value &&
      !recalculating.value && !linesStale.value
    )

    const placeOrder = async () => {
      if (!canSubmit.value) return
      submitting.value = true
      submitError.value = null
      confirmation.value = null
      try {
        confirmation.value = await api.createRestockingOrder({
          budget: budget.value,
          items: orderLines.value.map(l => ({ sku: l.sku, quantity: l.quantity }))
        })
        // Deselect everything so a second click cannot create an identical order;
        // the user must reselect or move the slider to order again.
        lines.value.forEach(l => { l.selected = false })
      } catch (err) {
        // Surface the server's validation message (budget exceeded, unknown sku, ...) when present.
        submitError.value = err.response?.data?.detail || t('restocking.submitError')
        console.error('Failed to submit restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(loadRecommendations)
    onUnmounted(() => clearTimeout(debounceTimer))

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrency,
      formatCurrencyWithDecimals,
      loading,
      loaded,
      recalculating,
      error,
      budget,
      sliderMax,
      lines,
      submitting,
      submitError,
      confirmation,
      onBudgetInput,
      lineCost,
      isInvalidQuantity,
      overBudget,
      orderLines,
      selectedTotal,
      remainingBudget,
      orderLeadTime,
      canSubmit,
      placeOrder,
      formatDate
    }
  }
}
</script>

<style scoped>
.budget-card {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
}

.budget-label {
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.budget-slider {
  flex: 1;
  min-width: 200px;
}

.budget-value {
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  min-width: 100px;
  text-align: right;
}

.help-text {
  flex-basis: 100%;
  margin: 0;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-4);
  border-radius: var(--radius-sm);
  margin-bottom: var(--space-5);
  font-size: var(--text-base);
}

.success-banner {
  background: var(--color-success-soft);
  border: 1px solid var(--color-success-soft);
  color: var(--color-success);
}

.error-banner {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger-soft);
  color: var(--color-danger);
}

.banner-link {
  color: var(--color-accent);
  font-weight: var(--weight-semibold);
  text-decoration: none;
}

.banner-link:hover {
  text-decoration: underline;
}

.sku {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.qty-input {
  width: 90px;
  padding: var(--space-1) var(--space-2);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
}

.recalculating {
  font-style: italic;
}

.qty-input.invalid {
  border-color: var(--color-danger);
  background: var(--color-danger-soft);
}

.place-order-btn {
  padding: var(--space-2) var(--space-5);
  background: var(--color-text);
  color: var(--color-on-accent);
  border: none;
  border-radius: var(--radius-sm);
  font-weight: var(--weight-semibold);
  cursor: pointer;
}

.place-order-btn:disabled {
  background: var(--color-border);
  cursor: not-allowed;
}
</style>
