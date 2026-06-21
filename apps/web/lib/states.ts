export const STATES = [
  'QUOTE_SENT',
  'AWAITING_RESPONSE',
  'ENGAGED_NO_REPLY',
  'OBJECTION_RAISED',
  'APPOINTMENT_REQUESTED',
  'APPOINTMENT_BOOKED',
  'READY_TO_CLOSE',
  'GHOSTED',
  'HUMAN_HANDOFF',
  'WON',
  'LOST'
] as const;

export type SequenceState = (typeof STATES)[number];
