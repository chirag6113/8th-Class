import { Link, useParams } from 'react-router-dom'
import { ResultView } from '../components/ResultView'
import { Loading, Problem } from '../components/ui'
import { useApp } from '../state'
import { useLoad } from './Info'

export default function HistoryItem() {
  const { t, date } = useApp()
  const { data, error, load } = useLoad('/my/assessments/' + useParams().id)
  return (
    <div className="wrap py-8">
      <div className="mb-5 flex flex-wrap items-center gap-x-5"><Link to="/dashboard" className="btn btn-text px-0">{t('hist.back')}</Link>{data && <p className="text-soft">{t('hist.from', { date: date(data.summary.createdAt) })}</p>}</div>
      {error ? <Problem error={error} retry={load} /> : data ? <ResultView result={data.result} /> : <Loading />}
    </div>
  )
}
