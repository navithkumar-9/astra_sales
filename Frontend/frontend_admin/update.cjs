const fs = require('fs');
let content = fs.readFileSync('src/App.jsx', 'utf8');

content = content.replace(
  "const QuotedOver90 = lazy(() => import('./pages/QuotedOver90'));",
  "const QuotedOver90 = lazy(() => import('./pages/QuotedOver90'));\nconst BudgetaryQuote = lazy(() => import('./pages/BudgetaryQuote'));"
);

content = content.replace(
  `<Route
                                path="/pipeline/open-l1"`,
  `<Route
                                path="/pipeline/budgetary-quote"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <BudgetaryQuote />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/open-l1"`
);

fs.writeFileSync('src/App.jsx', content);
