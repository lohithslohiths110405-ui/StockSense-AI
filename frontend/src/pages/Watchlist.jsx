import { useEffect, useMemo, useState } from 'react'
import AddWatchlistForm from '../components/watchlist/AddWatchlistForm'
import DataState from '../components/common/DataState'
import WatchlistTable from '../components/watchlist/WatchlistTable'
import WatchlistToolbar from '../components/watchlist/WatchlistToolbar'
import { addToWatchlist, listWatchlist, removeFromWatchlist } from '../services/watchlistService'
import PageHeader from '../components/common/PageHeader'

function Watchlist() {
  const [items, setItems] = useState([])
  const [search, setSearch] = useState('')
  const [market, setMarket] = useState('ALL')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showAdd, setShowAdd] = useState(false)

  async function load() {
    setLoading(true); setError('')
    try { setItems(await listWatchlist()) } catch (requestError) { setError(requestError.response?.data?.detail || 'Watchlist data is unavailable. Sign in to load saved stocks.') } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])
  const filtered = useMemo(() => items.filter((item) => item.ticker.toLowerCase().includes(search.toLowerCase()) && (market === 'ALL' || item.market === market)), [items, search, market])
  async function add(ticker, selectedMarket) { try { const item = await addToWatchlist({ ticker: ticker.toUpperCase(), market: selectedMarket }); setItems((current) => [...current, item]); setShowAdd(false) } catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to add this stock to the watchlist.') } }
  async function remove(item) { if (!window.confirm(`Remove ${item.ticker} from your watchlist?`)) return; try { await removeFromWatchlist(item.id); setItems((current) => current.filter((entry) => entry.id !== item.id)) } catch (requestError) { setError(requestError.response?.data?.detail || 'Unable to remove this stock.') } }

  return <><PageHeader title="Watchlist" description="Keep the symbols you want to monitor in one focused view." /><div className="space-y-5"><WatchlistToolbar search={search} market={market} onSearch={setSearch} onMarket={setMarket} onAdd={() => setShowAdd((value) => !value)} />{showAdd && <AddWatchlistForm onSubmit={add} onCancel={() => setShowAdd(false)} />}{error && <DataState error={error} />}{!error && !loading && filtered.length === 0 ? <DataState empty emptyMessage={items.length === 0 ? 'Your watchlist is empty. Add a stock to start monitoring it.' : 'No saved stocks match these filters.'} /> : null}{!error && (loading || filtered.length > 0) ? (loading ? <DataState loading /> : <WatchlistTable items={filtered} onRemove={remove} />) : null}</div></>
}

export default Watchlist
