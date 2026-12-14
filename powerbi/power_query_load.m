// Power Query (M) — Load fraud_detection_results.csv into Power BI Desktop
// Update FilePath if you move the project folder.

let
    FilePath = "C:\Users\pc\Downloads\HCL_TECH_PROJECT-20261214T061424Z-1-001\HCL_TECH_PROJECT\fraud_detection_results.csv",
    Source = Csv.Document(File.Contents(FilePath), [Delimiter=",", Columns=44, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedColumns = Table.TransformColumnTypes(PromotedHeaders, {
        {"cc_num", type text},
        {"merchant", type text},
        {"category", type text},
        {"amt", type number},
        {"first", type text},
        {"last", type text},
        {"gender", type text},
        {"city", type text},
        {"state", type text},
        {"zip", type text},
        {"lat", type number},
        {"long", type number},
        {"city_pop", Int64.Type},
        {"job", type text},
        {"dob", type date},
        {"trans_num", type text},
        {"unix_time", Int64.Type},
        {"merch_lat", type number},
        {"merch_long", type number},
        {"is_fraud", Int64.Type},
        {"trans_dt", type datetime},
        {"amt_imputed", Int64.Type},
        {"amt_outlier", Int64.Type},
        {"hour", Int64.Type},
        {"day_of_week", type text},
        {"month", Int64.Type},
        {"date", type date},
        {"age", Int64.Type},
        {"age_group", type text},
        {"amt_band", type text},
        {"distance_km", type number},
        {"is_night", Int64.Type},
        {"high_amount_flag", Int64.Type},
        {"transaction_hour", Int64.Type},
        {"night_flag", Int64.Type},
        {"velocity_24h", Int64.Type},
        {"velocity_flag", Int64.Type},
        {"risk_score", Int64.Type},
        {"risk_category", type text},
        {"fraud_flag", Int64.Type},
        {"distance_flag", Int64.Type},
        {"enhanced_risk_score", Int64.Type},
        {"enhanced_fraud_flag", Int64.Type}
    }),
    AddedCardholderName = Table.AddColumn(TypedColumns, "cardholder_name", each [first] & " " & [last], type text),
    AddedOutcome = Table.AddColumn(AddedCardholderName, "detection_outcome", each
        if [fraud_flag] = 1 and [is_fraud] = 1 then "True Positive"
        else if [fraud_flag] = 1 and [is_fraud] = 0 then "False Positive"
        else if [fraud_flag] = 0 and [is_fraud] = 1 then "False Negative"
        else "True Negative",
        type text
    ),
    AddedTimeWindow = Table.AddColumn(AddedOutcome, "time_window", each
        if [night_flag] = 1 then "Night (22:00-03:59)" else "Day (04:00-21:59)",
        type text
    )
in
    AddedTimeWindow
