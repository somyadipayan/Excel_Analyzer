<template>
  <section class="card">
    <h2>Ask Questions</h2>
    <div class="chat-box">
      <article v-for="(message, idx) in messages" :key="idx" :class="['msg', message.role]">
        <strong>{{ message.role === 'user' ? 'You' : 'Analyzer' }}</strong>
        <pre>{{ message.text }}</pre>
      </article>
    </div>
    <div class="chat-input">
      <textarea v-model="question" rows="3" placeholder="Ask anything about your workbook"></textarea>
      <button :disabled="!canAsk || loading" @click="submit">
        {{ loading ? 'Thinking...' : 'Send' }}
      </button>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
  </section>
</template>

<script setup>
import { ref } from 'vue';

const props = defineProps({
  canAsk: { type: Boolean, default: false },
  onAsk: { type: Function, required: true }
});

const question = ref('');
const messages = ref([]);
const loading = ref(false);
const error = ref('');

async function submit() {
  if (!question.value.trim()) return;
  const current = question.value.trim();
  messages.value.push({ role: 'user', text: current });
  messages.value.push({ role: 'assistant', text: '' });
  question.value = '';
  loading.value = true;
  error.value = '';

  try {
    await props.onAsk(current, (chunk) => {
      messages.value[messages.value.length - 1].text += chunk;
    });
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}
</script>
