-- New conversations should be labelled as using Brain-X's own model,
-- not a retired third-party hosted model identifier.
ALTER TABLE public.conversations
  ALTER COLUMN model SET DEFAULT 'brainx-self-trained';
