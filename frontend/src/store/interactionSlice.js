import { createSlice } from '@reduxjs/toolkit'

const initialState = {
  interactionId: null,
  fields: {
    hcp_name: '',
    interaction_type: 'Meeting',
    interaction_date: '',
    interaction_time: '',
    attendees: [],
    topics_discussed: '',
    sentiment: '',
    materials_shared: [],
  },
  lastChangedFields: [],
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    // The ONLY way the form is meant to be populated: driven by the AI
    // assistant's tool-call results coming back from /api/chat.
    applyFormUpdate(state, action) {
      const { form_state, changed_fields, interaction_id } = action.payload
      state.fields = { ...state.fields, ...form_state }
      state.lastChangedFields = changed_fields || []
      if (interaction_id) state.interactionId = interaction_id
    },
    resetForm() {
      return initialState
    },
  },
})

export const { applyFormUpdate, resetForm } = interactionSlice.actions
export default interactionSlice.reducer
