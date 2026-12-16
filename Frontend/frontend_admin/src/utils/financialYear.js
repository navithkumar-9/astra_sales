
export const getCurrentFinancialYear = () => {
    const today = new Date();
    const month = today.getMonth() + 1;
    const year = today.getFullYear();
    const startYear = month >= 4 ? year : year - 1;
    const endYear = startYear + 1;
    return `${startYear}-${String(endYear).slice(-2)}`;
};

export const getFinancialYearOptions = (currentFy = getCurrentFinancialYear()) => {
    const [startYearStr] = currentFy.split('-');
    const currentStartYear = parseInt(startYearStr, 10) || 2026;

    const options = [
        { value: 'all', label: 'All Financial Years' },
    ];

    for (let sy = currentStartYear; sy >= currentStartYear - 3; sy--) {
        const ey = sy + 1;
        const code = `${sy}-${String(ey).slice(-2)}`;
        const isCurrent = code === currentFy;
        options.push({
            value: code,
            label: `FY ${code}${isCurrent ? ' (Current)' : ''}`,
            isCurrent,
        });
    }

    return options;
};
