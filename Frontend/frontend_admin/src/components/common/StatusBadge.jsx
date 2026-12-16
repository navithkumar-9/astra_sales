import { getStatusBadgeStyle } from '../../utils/formatters';

const StatusBadge = ({ status, size = 'normal', className = '', style = {} }) => {
    const config = getStatusBadgeStyle(status);
    const isSmall = size === 'small' || size === 'sm';

    return (
        <span
            className={`badge rounded-pill d-inline-flex align-items-center justify-content-center ${className}`}
            style={{
                backgroundColor: config.bg,
                color: config.color,
                border: `1px solid ${config.border}`,
                fontSize: isSmall ? '0.68rem' : '0.74rem',
                fontWeight: 600,
                padding: isSmall ? '3px 8px' : '5px 12px',
                lineHeight: 1.2,
                whiteSpace: 'nowrap',
                letterSpacing: '0.2px',
                ...style,
            }}
        >
            {status || config.label}
        </span>
    );
};

export default StatusBadge;
