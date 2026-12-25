// Small pieces shared by several pages.
export function Message({ error, success }) {
  return (
    <>
      {error && <p className="error" role="alert">{error}</p>}
      {success && <p className="success" role="status">{success}</p>}
    </>
  );
}

export function FilterSelect({ label, value, options, onChange, all = "All" }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">{all}</option>
        {options.map((option) => {
          const { value: optionValue, text } =
            typeof option === "string" ? { value: option, text: option } : option;
          return <option key={optionValue} value={optionValue}>{text}</option>;
        })}
      </select>
    </label>
  );
}

export function Pager({ offset, limit, total, onChange }) {
  const last = Math.min(offset + limit, total);
  return (
    <nav className="pager" aria-label="Pages">
      <button type="button" className="secondary" disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - limit))}>Previous</button>
      <span>{total === 0 ? "0 results" : `${offset + 1}–${last} of ${total}`}</span>
      <button type="button" className="secondary" disabled={last >= total}
        onClick={() => onChange(offset + limit)}>Next</button>
    </nav>
  );
}

export function formatTime(value) {
  return new Date(value).toLocaleString();
}
