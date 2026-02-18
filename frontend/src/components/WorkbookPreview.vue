<template>
  <section class="card" v-if="workbook">
    <h2>Workbook Summary</h2>
    <p><strong>File:</strong> {{ workbook.filename }}</p>
    <p><strong>Sheets:</strong> {{ workbook.sheets.join(', ') }}</p>

    <label>
      Preferred Sheet
      <select :value="selectedSheet" @change="$emit('update:selectedSheet', $event.target.value)">
        <option value="">Auto</option>
        <option v-for="sheet in workbook.sheets" :key="sheet" :value="sheet">{{ sheet }}</option>
      </select>
    </label>

    <div v-for="sheet in workbook.sheets" :key="sheet" class="table-wrap">
      <h3>{{ sheet }}</h3>
      <table v-if="(workbook.preview[sheet] || []).length">
        <thead>
          <tr>
            <th v-for="col in Object.keys(workbook.preview[sheet][0])" :key="col">{{ col }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, idx) in workbook.preview[sheet].slice(0, 5)" :key="idx">
            <td v-for="(val, key) in row" :key="`${idx}-${key}`">{{ val }}</td>
          </tr>
        </tbody>
      </table>
      <p v-else>No preview rows.</p>
    </div>
  </section>
</template>

<script setup>
defineProps({
  workbook: { type: Object, default: null },
  selectedSheet: { type: String, default: '' }
});

defineEmits(['update:selectedSheet']);
</script>
