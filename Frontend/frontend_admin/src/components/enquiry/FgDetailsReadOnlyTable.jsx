const parsePositiveValue = (val) =>
    val !== null && val !== undefined && val !== '' && Number(val) > 0 ? val : null;

const FgDetailsReadOnlyTable = ({ fgDetails = [] }) => (
    <>
        <h6 className="font-weight-bold text-primary mb-3 pb-2 border-bottom">Finished Goods (FG) List</h6>
        <div className="table-responsive bg-light rounded shadow-sm border mb-2">
            <table className="table table-sm table-hover mb-0">
                <thead>
                    <tr>
                        <th className="ps-3 text-secondary py-2">FG Part No</th>
                        <th className="text-secondary py-2">Description</th>
                        <th className="text-secondary text-end py-2">Quantity</th>
                        <th className="text-secondary text-end py-2">Transcon Value (₹)</th>
                        <th className="text-secondary pe-3 text-end py-2">L1 Value (₹)</th>
                    </tr>
                </thead>
                <tbody>
                    {fgDetails.length === 0 ? (
                        <tr>
                            <td colSpan="5" className="text-center p-3 text-muted">
                                No FG details associated.
                            </td>
                        </tr>
                    ) : (
                        fgDetails.map((detail, idx) => {
                            const transconVal = parsePositiveValue(detail.transcon_value);
                            const l1Val = parsePositiveValue(detail.l1_value);
                            return (
                                <tr key={detail.id || idx}>
                                    <td className="ps-3 font-weight-semibold text-dark py-2">{detail.fg_part_no}</td>
                                    <td className="text-muted py-2">{detail.description || 'N/A'}</td>
                                    <td className="text-end font-weight-bold py-2">{detail.qty}</td>
                                    <td className="text-end font-weight-semibold text-dark py-2">
                                        {transconVal ? `₹${Number(transconVal).toLocaleString('en-IN')}` : '-'}
                                    </td>
                                    <td className="pe-3 text-end font-weight-semibold text-dark py-2">
                                        {l1Val ? `₹${Number(l1Val).toLocaleString('en-IN')}` : '-'}
                                    </td>
                                </tr>
                            );
                        })
                    )}
                </tbody>
            </table>
        </div>
    </>
);

export default FgDetailsReadOnlyTable;
