import { createSlice } from '@reduxjs/toolkit'
import { createAsyncThunk } from '@reduxjs/toolkit'
import { sendChatMessage } from '../api/client'
import { applyFormUpdate } from './interactionSlice'

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async (message, { getState, dispatch, rejectWithValue }) => {
    try {
      const state = getState()
      const res = await sendChatMessage({
        session_id: state.chat.sessionId,
        message,
        form_state: state.interaction.fields,
      })
      dispatch(
        applyFormUpdate({
          form_state: res.data.form_state,
          changed_fields: res.data.changed_fields,
          interaction_id: res.data.interaction_id,
        })
      )
      return res.data
    } catch (err) {
      return rejectWithValue(err?.response?.data?.detail || err.message)
    }
  }
)

const initialState = {
  sessionId: null,
  messages: [
    {
      role: 'assistant',
      content:
        'Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.',
    },
  ],
  status: 'idle', // idle | loading | error
  error: null,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: 'user', content: action.payload })
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.status = 'loading'
        state.error = null
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'idle'
        state.sessionId = action.payload.session_id
        state.messages.push({ role: 'assistant', content: action.payload.reply })
        ;(action.payload.suggestions || []).forEach((s) => {
          state.messages.push({ role: 'assistant', content: s })
        })
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = 'error'
        state.error = action.payload
        state.messages.push({
          role: 'assistant',
          content: `⚠️ Something went wrong: ${action.payload}`,
        })
      })
  },
})

export const { addUserMessage } = chatSlice.actions
export default chatSlice.reducer
