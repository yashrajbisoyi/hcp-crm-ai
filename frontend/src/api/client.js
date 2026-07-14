import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export const sendChatMessage = (payload) => api.post('/chat', payload)
export const fetchInteractions = (hcpName) =>
  api.get('/interactions', { params: hcpName ? { hcp_name: hcpName } : {} })
export const fetchHcps = (q) => api.get('/hcps', { params: q ? { q } : {} })

export default api
