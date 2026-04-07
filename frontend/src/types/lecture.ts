export interface Lecture {
  id: number;
  title: string;
  status: 'pending' | 'processing' | 'completed' | 'error';
  file_path?: string;
  source_url?: string;
  file_type?: string;
  language?: string;
  target_language?: string;
  transcription?: string;
  summary?: string;
  notes?: string;
  quiz?: string;
  translation?: string;
  created_at?: string;
  updated_at?: string;
  user_id?: number;
}
