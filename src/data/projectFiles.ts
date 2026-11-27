import rawReadme from '../../README.md?raw';
import rawSynopsis from '../../docs/project_synopsis.md?raw';
import rawSrs from '../../docs/srs.md?raw';
import rawProblemKpis from '../../docs/problem_statement_and_kpis.md?raw';
import rawDataDict from '../../docs/data_dictionary.md?raw';
import rawErSchema from '../../docs/er_star_schema.md?raw';
import rawDataQuality from '../../docs/data_quality_report.md?raw';
import rawInsights from '../../docs/insights_summary.md?raw';
import rawPowerBi from '../../docs/powerbi_dashboard_guide.md?raw';
import rawExcelGuide from '../../docs/excel_powerquery_and_dashboard.md?raw';
import rawPythonScript from '../../python/expense_categoriser.py?raw';
import rawCleanPipeline from '../../python/clean_data_pipeline.py?raw';
import rawSyntheticGen from '../../python/generate_synthetic_data.py?raw';
import rawSqliteRunner from '../../python/run_sqlite_pipeline.py?raw';
import rawKpiCharts from '../../python/generate_kpis_and_charts.py?raw';
import rawTestPipeline from '../../tests/test_pipeline.py?raw';
import rawStreamlitApp from '../../app/streamlit_app.py?raw';
import rawNotebook from '../../notebooks/personal_expense_analysis.ipynb?raw';
import rawSqliteSchema from '../../sql/schema.sql?raw';
import rawSqliteQueries from '../../sql/queries.sql?raw';
import rawSqlDdl from '../../sql/01_ddl.sql?raw';
import rawSqlLoad from '../../sql/02_load_data.sql?raw';
import rawSqlViews from '../../sql/03_queries_and_views.sql?raw';
import rawPlsqlCheck from '../../sql/04_plsql_budget_check.sql?raw';
import rawGenCategoriesCsv from '../../data/raw/categories.csv?raw';
import rawGenBudgetsCsv from '../../data/raw/monthly_budgets.csv?raw';
import rawGenExpensesCsv from '../../data/raw/raw_expenses.csv?raw';
import rawCleanExpensesCsv from '../../data/clean/clean_expenses.csv?raw';
import rawQuarantinedCsv from '../../data/clean/quarantined_expenses.csv?raw';
import rawDqLogCsv from '../../data/clean/data_quality_log.csv?raw';
import rawKpisJson from '../../reports/kpis.json?raw';
import rawTestResultsCsv from '../../reports/test_results.csv?raw';

export interface ProjectFileEntry {
  id: string;
  path: string;
  filename: string;
  content: string;
}

export const PROJECT_FILES: ProjectFileEntry[] = [
  { id: 'synopsis', path: 'docs/project_synopsis.md', filename: 'project_synopsis.md', content: rawSynopsis },
  { id: 'srs', path: 'docs/srs.md', filename: 'srs.md', content: rawSrs },
  { id: 'problem-kpis', path: 'docs/problem_statement_and_kpis.md', filename: 'problem_statement_and_kpis.md', content: rawProblemKpis },
  { id: 'data-dict', path: 'docs/data_dictionary.md', filename: 'data_dictionary.md', content: rawDataDict },
  { id: 'readme', path: 'README.md', filename: 'README.md', content: rawReadme },
  { id: 'er-schema', path: 'docs/er_star_schema.md', filename: 'er_star_schema.md', content: rawErSchema },
  { id: 'data-quality', path: 'docs/data_quality_report.md', filename: 'data_quality_report.md', content: rawDataQuality },
  { id: 'insights', path: 'docs/insights_summary.md', filename: 'insights_summary.md', content: rawInsights },
  { id: 'powerbi-guide', path: 'docs/powerbi_dashboard_guide.md', filename: 'powerbi_dashboard_guide.md', content: rawPowerBi },
  { id: 'excel-guide', path: 'docs/excel_powerquery_and_dashboard.md', filename: 'excel_powerquery_and_dashboard.md', content: rawExcelGuide },
  { id: 'test-pipeline', path: 'tests/test_pipeline.py', filename: 'test_pipeline.py', content: rawTestPipeline },
  { id: 'streamlit-app', path: 'app/streamlit_app.py', filename: 'streamlit_app.py', content: rawStreamlitApp },
  { id: 'notebook', path: 'notebooks/personal_expense_analysis.ipynb', filename: 'personal_expense_analysis.ipynb', content: rawNotebook },
  { id: 'synthetic-gen', path: 'python/generate_synthetic_data.py', filename: 'generate_synthetic_data.py', content: rawSyntheticGen },
  { id: 'clean-pipeline', path: 'python/clean_data_pipeline.py', filename: 'clean_data_pipeline.py', content: rawCleanPipeline },
  { id: 'sqlite-runner', path: 'python/run_sqlite_pipeline.py', filename: 'run_sqlite_pipeline.py', content: rawSqliteRunner },
  { id: 'kpi-charts', path: 'python/generate_kpis_and_charts.py', filename: 'generate_kpis_and_charts.py', content: rawKpiCharts },
  { id: 'python-cleaner', path: 'python/expense_categoriser.py', filename: 'expense_categoriser.py', content: rawPythonScript },
  { id: 'sqlite-schema', path: 'sql/schema.sql', filename: 'schema.sql', content: rawSqliteSchema },
  { id: 'sqlite-queries', path: 'sql/queries.sql', filename: 'queries.sql', content: rawSqliteQueries },
  { id: 'sql-ddl', path: 'sql/01_ddl.sql', filename: '01_ddl.sql', content: rawSqlDdl },
  { id: 'sql-load', path: 'sql/02_load_data.sql', filename: '02_load_data.sql', content: rawSqlLoad },
  { id: 'sql-views', path: 'sql/03_queries_and_views.sql', filename: '03_queries_and_views.sql', content: rawSqlViews },
  { id: 'plsql-check', path: 'sql/04_plsql_budget_check.sql', filename: '04_plsql_budget_check.sql', content: rawPlsqlCheck },
  { id: 'raw-gen-expenses', path: 'data/raw/raw_expenses.csv', filename: 'raw_expenses.csv', content: rawGenExpensesCsv },
  { id: 'raw-gen-budgets', path: 'data/raw/monthly_budgets.csv', filename: 'monthly_budgets.csv', content: rawGenBudgetsCsv },
  { id: 'raw-gen-categories', path: 'data/raw/categories.csv', filename: 'categories.csv', content: rawGenCategoriesCsv },
  { id: 'clean-expenses', path: 'data/clean/clean_expenses.csv', filename: 'clean_expenses.csv', content: rawCleanExpensesCsv },
  { id: 'quarantined-expenses', path: 'data/clean/quarantined_expenses.csv', filename: 'quarantined_expenses.csv', content: rawQuarantinedCsv },
  { id: 'dq-log', path: 'data/clean/data_quality_log.csv', filename: 'data_quality_log.csv', content: rawDqLogCsv },
  { id: 'kpis-json', path: 'reports/kpis.json', filename: 'kpis.json', content: rawKpisJson },
  { id: 'test-results', path: 'reports/test_results.csv', filename: 'test_results.csv', content: rawTestResultsCsv },
];
