import React from 'react'
import { useSelector } from 'react-redux'

const highlight = (changed, field) => (changed?.includes(field) ? 'field-highlight' : '')

export default function InteractionForm() {
  const { fields, lastChangedFields } = useSelector((s) => s.interaction)

  const materials = fields.materials_shared || []
  const attendees = fields.attendees || []

  return (
    <div className="panel form-panel">
      <h1 className="panel-title">Log HCP Interaction</h1>

      <section>
        <h2 className="section-title">Interaction Details</h2>

        <div className="field-row">
          <div className="field">
            <label>HCP Name</label>
            <input
              readOnly
              className={highlight(lastChangedFields, 'hcp_name')}
              value={fields.hcp_name || ''}
              placeholder="Populated by AI Assistant →"
            />
          </div>
          <div className="field">
            <label>Interaction Type</label>
            <select readOnly className={highlight(lastChangedFields, 'interaction_type')} value={fields.interaction_type || 'Meeting'}>
              <option>Meeting</option>
              <option>Call</option>
              <option>Email</option>
              <option>Conference</option>
            </select>
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label>Date</label>
            <input
              type="date"
              readOnly
              className={highlight(lastChangedFields, 'interaction_date')}
              value={fields.interaction_date || ''}
            />
          </div>
          <div className="field">
            <label>Time</label>
            <input
              type="text"
              readOnly
              className={highlight(lastChangedFields, 'interaction_time')}
              value={fields.interaction_time || ''}
              placeholder="--:-- --"
            />
          </div>
        </div>

        <div className="field">
          <label>Attendees</label>
          <div className={`chip-input ${highlight(lastChangedFields, 'attendees')}`}>
            {attendees.length === 0 && <span className="placeholder">Enter names or search...</span>}
            {attendees.map((a, i) => (
              <span className="chip" key={i}>{a}</span>
            ))}
          </div>
        </div>

        <div className="field">
          <label>Topics Discussed</label>
          <textarea
            readOnly
            className={highlight(lastChangedFields, 'topics_discussed')}
            value={fields.topics_discussed || ''}
            rows={3}
          />
          <div className="hint">🎙 Summarize from Voice Note (Requires Consent)</div>
        </div>

        <div className="field">
          <label>Materials Shared / Samples Distributed</label>
          <div className={`chip-input ${highlight(lastChangedFields, 'materials_shared')}`}>
            {materials.length === 0 && <span className="placeholder">None yet</span>}
            {materials.map((m, i) => (
              <span className="chip" key={i}>{m}</span>
            ))}
          </div>
        </div>

        <div className="field">
          <label>Sentiment</label>
          <input
            readOnly
            className={`sentiment ${(fields.sentiment || '').toLowerCase()} ${highlight(lastChangedFields, 'sentiment')}`}
            value={fields.sentiment || ''}
            placeholder="Positive / Neutral / Negative"
          />
        </div>
      </section>

      <p className="ai-note">
        This form is populated exclusively by the AI Assistant on the right — describe the
        interaction in chat instead of typing here.
      </p>
    </div>
  )
}
