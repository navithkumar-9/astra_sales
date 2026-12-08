import StagePipelinePage from '../components/enquiry/StagePipelinePage';

const WON_CONTEXT = { status: 'Won', is_pipeline: true };

const Won = () => (
    <StagePipelinePage
        title="Won"
        subtitle="Manage project enquiries in Won stage"
        defaultStatus="Won"
        contextFilters={WON_CONTEXT}
        emptyMessage="No enquiries in Won stage."
        fetchErrorMessage="Failed to fetch Won enquiries."
    />
);

export default Won;
