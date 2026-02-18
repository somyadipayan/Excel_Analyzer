<template>
  <main class="app-shell">
    <header>
      <h1>Excel Analyzer</h1>
      <p>Upload any workbook and ask natural-language questions with low-latency responses.</p>
    </header>

    <FileUpload :on-upload="handleUpload" @uploaded="onUploaded" />
    <WorkbookPreview :workbook="workbook" v-model:selectedSheet="selectedSheet" />
    <ChatPanel :can-ask="Boolean(workbook?.file_id)" :on-ask="handleAsk" />
  </main>
</template>

<script setup>
import { ref } from 'vue';
import ChatPanel from './components/ChatPanel.vue';
import FileUpload from './components/FileUpload.vue';
import WorkbookPreview from './components/WorkbookPreview.vue';
import { streamAnswer, uploadWorkbook } from './services/api';

const workbook = ref(null);
const selectedSheet = ref('');

async function handleUpload(file) {
  return uploadWorkbook(file);
}

function onUploaded(result) {
  workbook.value = result;
  selectedSheet.value = '';
}

async function handleAsk(question, onChunk) {
  if (!workbook.value?.file_id) {
    throw new Error('Upload a workbook first.');
  }

  await streamAnswer(
    {
      file_id: workbook.value.file_id,
      question,
      preferred_sheet: selectedSheet.value || null
    },
    onChunk
  );
}
</script>
