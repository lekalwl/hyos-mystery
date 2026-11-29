import { useMemo, useState } from 'react';
import { useContent, assetUrl, isOperatorBrowser } from '../content/store';
import { compileScript, investigationLines, type InvLine } from '../engine/script';
import { LogView } from '../components/player/LogView';
import { navigate } from '../lib/router';
import { SubPage } from '../components/SubPage';
import { formatTime, getBookmarks, getMemo, isCompleted, latestBookmark, requestStart } from '../lib/storage';

export function EpisodesPage() {
  const { data } = useContent();
  const episodes = data.episodes;
  const [selected, setSelected] = useState(episodes[0]?.id);
  const ep = episodes.find((e) => e.id === selected) ?? episodes[0];
  // table of contents: 8 episodes per page, opened on the page of the selected one
  const PER_PAGE = 8;
  const pages = Math.max(1, Math.ceil(episodes.length / PER_PAGE));
  const [page, setPage] = useState(() => Math.floor(Math.max(0, episodes.findIndex((e) => e.id === ep?.id)) / PER_PAGE));
  const curPage = Math.min(page, pages - 1);
  const [turn, setTurn] = useState<'next' | 'prev' | ''>('');
  const go = (to: number) => { setTurn(to > curPage ? 'next' : 'prev'); setPage(to); };
  const last = latestBookmark(ep.id);
  const marks = getBookmarks(ep.id).filter(Boolean).length;
  const memo = getMemo(ep.id);
  const done = isCompleted(ep.id);
  const [logFor, setLogFor] = useState<string | null>(null);
  const logEp = episodes.find((e) => e.id === logFor);
  const logSteps = useMemo(
    () => (logEp ? compileScript(logEp.script, { characters: data.characters, assets: data.assets, startOutfit: logEp.startOutfit, investigations: logEp.investigations }).steps : []),
    [logEp, data.characters, data.assets],
  );

  return (
    <SubPage kind="episodes" eyebrow="Episodes" title="에피소드">
      <div className="book-spread">
        <section className="leaf leaf-left" aria-labelledby="toc-h">
          <h2 id="toc-h" className="leaf-heading">
            <span>Contents</span>
            <small>목차</small>
          </h2>
          <ol className={`toc${turn ? ` turn-${turn}` : ''}`} key={curPage} start={curPage * PER_PAGE + 1}>
            {episodes.slice(curPage * PER_PAGE, (curPage + 1) * PER_PAGE).map((e) => (
              <li key={e.id}>
                <button
                  type="button"
                  className={`toc-row${e.id === ep.id ? ' is-current' : ''}${e.status === 'sealed' ? ' is-sealed' : ''}`}
                  aria-pressed={e.id === ep.id}
                  onClick={() => setSelected(e.id)}
                  onDoubleClick={() => e.status === 'available' && navigate(`episode-${e.id}`)}
                >
                  <span className="toc-num">{e.number}</span>
                  <span className="toc-title">
                    {e.title}
                    {e.test && <em className="test-badge">TEST</em>}
                  </span>
                  <span className="toc-dots" aria-hidden="true" />
                  <span className="toc-state">{e.status === 'available' ? '열람 가능' : '봉인'}</span>
                </button>
              </li>
            ))}
          </ol>
          {pages > 1 && (
            <nav className="toc-pager" aria-label="목차 페이지">
              <button type="button" onClick={() => go(curPage - 1)} disabled={curPage === 0} aria-label="이전 목차 페이지">‹ 이전</button>
              <span>{curPage + 1} / {pages}</span>
              <button type="button" onClick={() => go(curPage + 1)} disabled={curPage >= pages - 1} aria-label="다음 목차 페이지">다음 ›</button>
            </nav>
          )}
        </section>

        <span className="spine" aria-hidden="true" />

        <section className="leaf leaf-right" aria-live="polite">
          <figure className="ep-plate">
            <img src={assetUrl(ep.thumbnail) ?? assetUrl(`ph:cg:EPISODE ${ep.number}`) ?? ''} alt={`${ep.title} 썸네일`} />
          </figure>
          {/* fixed-size slots so the book never changes height between episodes */}
          <div className="ep-head">
            <p className="ep-number">Episode {ep.number}</p>
            <h2 className="ep-title">{ep.title}</h2>
            {ep.subtitle && <p className="ep-sub">{ep.subtitle}</p>}
          </div>
          <span className="ornament-rule" aria-hidden="true" />
          <div className="ep-foot">
            {ep.status === 'available' ? (
              <>
                <button type="button" className="seal-btn" onClick={() => navigate(`episode-${ep.id}`)}>
                  처음부터 읽기
                </button>
                <div className="ep-actions">
                  {last && (
                    <button type="button" className="seal-btn ghost small" onClick={() => { requestStart(ep.id, last.index); navigate(`episode-${ep.id}`); }}>
                      책갈피에서 이어 읽기
                    </button>
                  )}
                  {(done || isOperatorBrowser()) && (
                    <button type="button" className="seal-btn ghost small" onClick={() => setLogFor(ep.id)}>
                      대사 기록
                    </button>
                  )}
                </div>
                <p className="ep-reader-state">
                  {!done && <span>끝까지 읽으면 대사 기록이 열립니다</span>}
                  {(marks > 0 || memo.text.trim()) && (
                    <span>{[marks > 0 ? `책갈피 ${marks}개 · 최근 ${formatTime(last!.savedAt)}` : '', memo.text.trim() ? '메모 있음' : ''].filter(Boolean).join(' · ')}</span>
                  )}
                </p>
              </>
            ) : (
              <p className="sealed-note">원고가 도착하면 열람할 수 있습니다.</p>
            )}
          </div>
        </section>
      </div>
      {logEp && logSteps.length > 0 && (
        <LogView
          page
          steps={logSteps}
          upTo={logSteps.length - 1}
          current={0}
          investigations={logEp.investigations}
          invLog={Object.fromEntries(logSteps.flatMap((st, i) => {
            const inv = st.invest && logEp.investigations?.find((x) => x.id === st.invest);
            return inv ? [[i, investigationLines(st, inv, { characters: data.characters, assets: data.assets, startOutfit: logEp.startOutfit })]] : [];
          })) as Record<number, InvLine[]>}
          title={`Episode ${logEp.number} · ${logEp.title}`}
          onClose={() => setLogFor(null)}
          onJump={(i) => { requestStart(logEp.id, i); navigate(`episode-${logEp.id}`); }}
        />
      )}
    </SubPage>
  );
}
