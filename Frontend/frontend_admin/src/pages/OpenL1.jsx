import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const OPEN_L1_CONTEXT = { status: 'Open - L1', is_pipeline: true };

const OpenL1 = () => (
    <StagePipelinePage
        title="Open - L1"
        subtitle="Manage project enquiries in Open - L1 stage"
        defaultStatus="Open - L1"
        contextFilters={OPEN_L1_CONTEXT}
        emptyMessage="No enquiries in Open - L1 stage."
        fetchErrorMessage="Failed to fetch Open - L1 enquiries."
    />
);

export default OpenL1;
