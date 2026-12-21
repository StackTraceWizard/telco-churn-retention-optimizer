
// ============================================================================
// queries.pq - Power Query code for Power BI
// ============================================================================

// OPTION A: CSV FILES
// Create a text parameter named DataFolder with a trailing backslash.


// QUERY: customer_360

let
    Source = Csv.Document(
        File.Contents(DataFolder & "customer_360.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"customer_id", type text}, {"gender", type text},
        {"senior_citizen", Int64.Type}, {"tenure_months", Int64.Type},
        {"tenure_band", type text}, {"tenure_band_order", Int64.Type},
        {"contract", type text}, {"payment_method", type text},
        {"monthly_charges", type number}, {"total_charges", type number},
        {"churn_flag", Int64.Type}, {"churn_status", type text},
        {"internet_service", type text}, {"tech_support", type text},
        {"num_addon_services", Int64.Type},
        {"churn_probability", type number}, {"risk_tier", type text},
        {"value_12m", type number}, {"value_tier", type text},
        {"segment", type text}, {"expected_loss_12m", type number},
        {"offer_id", Int64.Type}, {"offer_name", type text},
        {"primary_driver", type text}, {"offer_cost", type number},
        {"offer_save_rate", type number},
        {"expected_revenue_saved", type number},
        {"net_benefit", type number}, {"priority_rank", Int64.Type},
        {"cumulative_offer_cost", type number}
    }, "en-US"),
    Renamed = Table.RenameColumns(Typed, {
        {"expected_loss_12m", "gross_profit_at_risk_12m"},
        {"expected_revenue_saved", "expected_gross_profit_saved"}
    })
in
    Renamed


// QUERY: segment_summary

let
    Source = Csv.Document(
        File.Contents(DataFolder & "segment_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"dimension", type text}, {"dimension_value", type text},
        {"customers", Int64.Type}, {"churners", Int64.Type},
        {"churn_rate_pct", type number},
        {"avg_monthly_charges", type number},
        {"churn_lift_vs_overall", type number}
    }, "en-US")
in
    Typed


// QUERY: tenure_curve

let
    Source = Csv.Document(
        File.Contents(DataFolder & "tenure_curve.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"tenure_months", Int64.Type}, {"customers", Int64.Type},
        {"churners", Int64.Type}, {"churn_rate_pct", type number},
        {"cumulative_churners", Int64.Type},
        {"cumulative_pct_of_all_churners", type number}
    }, "en-US")
in
    Typed


// QUERY: risk_value_matrix

let
    Source = Csv.Document(
        File.Contents(DataFolder & "risk_value_matrix.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"segment", type text}, {"risk_tier", type text},
        {"value_tier", type text}, {"risk_order", Int64.Type},
        {"customers", Int64.Type}, {"avg_predicted_churn", type number},
        {"actual_churn_rate", type number}, {"total_value_12m", type number},
        {"revenue_at_risk_12m", type number}
    }, "en-US"),
    Renamed = Table.RenameColumns(Typed, {
        {"revenue_at_risk_12m", "gross_profit_at_risk_12m"}
    })
in
    Renamed


// QUERY: offer_summary

let
    Source = Csv.Document(
        File.Contents(DataFolder & "offer_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"offer_id", Int64.Type}, {"offer_name", type text},
        {"primary_driver", type text}, {"customers_targeted", Int64.Type},
        {"total_cost", type number},
        {"expected_revenue_saved", type number},
        {"net_benefit", type number}, {"roi_per_dollar", type number}
    }, "en-US"),
    Renamed = Table.RenameColumns(Typed, {
        {"expected_revenue_saved", "expected_gross_profit_saved"}
    })
in
    Renamed


// QUERY: model_calibration

let
    Source = Csv.Document(
        File.Contents(DataFolder & "model_calibration.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"decile", Int64.Type}, {"customers", Int64.Type},
        {"avg_predicted", type number}, {"actual_churn_rate", type number}
    }, "en-US")
in
    Typed


// QUERY: model_coefficients

let
    Source = Csv.Document(
        File.Contents(DataFolder & "model_coefficients.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"feature", type text}, {"coefficient", type number},
        {"odds_ratio", type number}
    }, "en-US")
in
    Typed


// OPTION B: MYSQL
// Load vw_customer_360 and rename the query to customer_360.

let
    Source = MySQL.Database(
        "localhost:3306",
        "churn_retention",
        [ReturnSingleDatabase = true]
    ),
    View = Source{[
        Schema = "churn_retention",
        Item = "vw_customer_360"
    ]}[Data],
    Renamed = Table.RenameColumns(View, {
        {"expected_loss_12m", "gross_profit_at_risk_12m"},
        {"expected_revenue_saved", "expected_gross_profit_saved"}
    })
in
    Renamed
