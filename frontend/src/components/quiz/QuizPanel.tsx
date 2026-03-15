import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { quizApi } from '../../api/client'
import { CheckCircle, XCircle } from 'lucide-react'
import toast from 'react-hot-toast'

interface Props { slug: string; lessonId: string; onComplete?: () => void }

export default function QuizPanel({ slug, lessonId, onComplete }: Props) {
  const [answers, setAnswers] = useState<Record<string, string[]>>({})
  const [result, setResult] = useState<any>(null)

  const { data: quiz, isLoading } = useQuery({
    queryKey: ['quiz', slug, lessonId],
    queryFn: () => quizApi.get(slug, lessonId).then(r => r.data),
  })

  const submitMut = useMutation({
    mutationFn: () => quizApi.submit(slug, lessonId, answers),
    onSuccess: (res) => {
      setResult(res.data)
      if (res.data.passed) { toast.success(`Passed! Score: ${res.data.score}%`); onComplete?.() }
      else toast.error(`Score: ${res.data.score}% — Pass score: ${res.data.pass_score}%`)
    },
    onError: (e: any) => toast.error(e.response?.data?.detail || 'Submission failed'),
  })

  if (isLoading) return <div className="text-brand-muted text-sm py-4">Loading quiz…</div>
  if (!quiz) return null

  const toggle = (qid: string, choice: string, multi: boolean) => {
    setAnswers(prev => {
      const current = prev[qid] || []
      if (multi) {
        return { ...prev, [qid]: current.includes(choice) ? current.filter(c => c !== choice) : [...current, choice] }
      }
      return { ...prev, [qid]: [choice] }
    })
  }

  return (
    <div className="border border-brand-border rounded-xl p-6 mb-6 bg-brand-surface">
      <h3 className="font-bold text-lg mb-1">{quiz.title}</h3>
      <p className="text-brand-muted text-sm mb-6">Pass score: {quiz.pass_score}% · Max attempts: {quiz.max_attempts}</p>

      {quiz.questions.map((q: any, i: number) => (
        <div key={q.id} className="mb-6">
          <p className="font-semibold text-sm mb-3">{i + 1}. {q.body}</p>
          <div className="space-y-2">
            {q.choices?.map((c: any) => {
              const isMulti = q.question_type === 'multi_select'
              const selected = (answers[q.id] || []).includes(c.id)
              const feedback = result?.feedback?.[q.id]
              const correct = feedback && result.feedback[q.id].correct

              return (
                <label key={c.id} className={`flex items-center gap-3 px-4 py-3 rounded-lg border cursor-pointer transition-colors
                  ${selected ? 'border-brand-blue bg-blue-900/20' : 'border-brand-border hover:border-brand-border2'}
                  ${result ? (correct && selected ? 'border-brand-green bg-green-900/20' : !correct && selected ? 'border-red-500/60 bg-red-900/20' : '') : ''}
                `}>
                  <input type={isMulti ? 'checkbox' : 'radio'} name={q.id} checked={selected}
                    onChange={() => toggle(q.id, c.id, isMulti)} disabled={!!result} className="accent-brand-blue" />
                  <span className="text-sm">{c.text}</span>
                </label>
              )
            })}
          </div>
          {result?.feedback?.[q.id] && (
            <div className={`mt-2 flex items-center gap-2 text-xs ${result.feedback[q.id].correct ? 'text-brand-green' : 'text-red-400'}`}>
              {result.feedback[q.id].correct ? <CheckCircle size={13}/> : <XCircle size={13}/>}
              {result.feedback[q.id].explanation || (result.feedback[q.id].correct ? 'Correct!' : 'Incorrect')}
            </div>
          )}
        </div>
      ))}

      {!result ? (
        <button className="btn-primary" onClick={() => submitMut.mutate()} disabled={submitMut.isPending}>
          {submitMut.isPending ? 'Grading…' : 'Submit Quiz'}
        </button>
      ) : (
        <div className={`flex items-center gap-3 px-5 py-4 rounded-lg border ${result.passed ? 'border-brand-green bg-green-900/20' : 'border-red-500/40 bg-red-900/20'}`}>
          {result.passed ? <CheckCircle size={20} className="text-brand-green"/> : <XCircle size={20} className="text-red-400"/>}
          <div>
            <p className="font-bold">{result.passed ? '🎉 Passed!' : 'Not passed'}</p>
            <p className="text-sm text-brand-muted">{result.score}% — {result.correct_count}/{result.total_questions} correct</p>
          </div>
        </div>
      )}
    </div>
  )
}
