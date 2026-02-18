<template>
  <section class="card">
    <h2>Upload Workbook</h2>
    <input type="file" accept=".xlsx,.xls,.csv" @change="onSelect" />
    <button :disabled="!selected || loading" @click="submit">
      {{ loading ? 'Uploading...' : 'Upload' }}
    </button>
    <p v-if="error" class="error">{{ error }}</p>
  </section>
</template>

<script setup>
import { ref } from 'vue';

const emit = defineEmits(['uploaded']);
const props = defineProps({ onUpload: { type: Function, required: true } });

const selected = ref(null);
const loading = ref(false);
const error = ref('');

function onSelect(event) {
  selected.value = event.target.files[0] || null;
  error.value = '';
}

async function submit() {
  if (!selected.value) return;
  loading.value = true;
  error.value = '';
  try {
    const result = await props.onUpload(selected.value);
    emit('uploaded', result);
  } catch (err) {
    error.value = err?.response?.data?.detail || err.message;
  } finally {
    loading.value = false;
  }
}
</script>
