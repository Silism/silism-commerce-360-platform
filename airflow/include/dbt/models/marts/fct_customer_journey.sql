{{
    config(
        materialized='table',
        indexes=[
            {'columns': ['customer_fk']},
            {'columns': ['journey_stage']},
            {'columns': ['event_date']}
        ]
    )
}}

WITH customer_touchpoints AS (
    -- Web events (funnel stages)
    SELECT 
        we.customer_fk,
        we.event_date_key as event_date,
        we.event_type,
        we.session_id,
        'web_event' as touchpoint_type,
        we.event_type as touchpoint_detail,
        NULL as order_sk,
        NULL as support_ticket_sk,
        1 as touchpoint_sequence
    FROM {{ ref('stg_web_events') }} we
    WHERE we.customer_fk IS NOT NULL
    
    UNION ALL
    
    -- Orders (conversion events)
    SELECT 
        o.customer_fk,
        o.order_date as event_date,
        'order_placed' as event_type,
        NULL as session_id,
        'order' as touchpoint_type,
        o.order_status as touchpoint_detail,
        o.order_sk,
        NULL as support_ticket_sk,
        2 as touchpoint_sequence
    FROM {{ ref('stg_orders') }} o
    
    UNION ALL
    
    -- Support tickets (service events)
    SELECT 
        st.customer_fk,
        st.ticket_created_at as event_date,
        'support_ticket' as event_type,
        NULL as session_id,
        'support' as touchpoint_type,
        st.ticket_priority || ' - ' || st.ticket_status as touchpoint_detail,
        NULL as order_sk,
        st.ticket_sk as support_ticket_sk,
        3 as touchpoint_sequence
    FROM {{ ref('stg_support_tickets') }} st
    WHERE st.customer_fk IS NOT NULL
),

customer_journey_stages AS (
    SELECT 
        customer_fk,
        event_date,
        event_type,
        touchpoint_type,
        touchpoint_detail,
        order_sk,
        support_ticket_sk,
        
        -- Journey stage classification
        CASE 
            WHEN event_type = 'page_view' THEN 'Awareness'
            WHEN event_type = 'product_view' THEN 'Interest'
            WHEN event_type = 'add_to_cart' THEN 'Consideration'
            WHEN event_type = 'checkout_start' THEN 'Intent'
            WHEN event_type = 'order_placed' THEN 'Purchase'
            WHEN event_type = 'support_ticket' THEN 'Support'
            ELSE 'Other'
        END as journey_stage,
        
        -- Customer lifecycle stage at time of event
        ROW_NUMBER() OVER (PARTITION BY customer_fk ORDER BY event_date) as customer_event_sequence,
        
        -- Time since previous event
        LAG(event_date) OVER (PARTITION BY customer_fk ORDER BY event_date) as prev_event_date,
        
        -- Next event preview
        LEAD(event_type) OVER (PARTITION BY customer_fk ORDER BY event_date) as next_event_type,
        LEAD(event_date) OVER (PARTITION BY customer_fk ORDER BY event_date) as next_event_date
        
    FROM customer_touchpoints
),

journey_metrics AS (
    SELECT 
        *,
        -- Time calculations
        CASE 
            WHEN prev_event_date IS NOT NULL THEN 
                DATE_DIFF('day', prev_event_date, event_date)
            ELSE NULL
        END as days_since_prev_event,
        
        CASE 
            WHEN next_event_date IS NOT NULL THEN 
                DATE_DIFF('day', event_date, next_event_date)
            ELSE NULL
        END as days_to_next_event,
        
        -- Conversion flags
        CASE 
            WHEN journey_stage = 'Purchase' THEN TRUE 
            ELSE FALSE 
        END as is_conversion_event,
        
        CASE 
            WHEN journey_stage = 'Support' THEN TRUE 
            ELSE FALSE 
        END as is_support_event,
        
        -- Session-based metrics (for web events)
        CASE 
            WHEN touchpoint_type = 'web_event' THEN
                COUNT(*) OVER (
                    PARTITION BY customer_fk, DATE(event_date) 
                    ORDER BY event_date 
                    ROWS UNBOUNDED PRECEDING
                )
            ELSE NULL
        END as daily_web_events_count,
        
        -- Customer maturity at event time
        CASE 
            WHEN customer_event_sequence = 1 THEN 'First Touch'
            WHEN customer_event_sequence <= 5 THEN 'Early Stage'
            WHEN customer_event_sequence <= 20 THEN 'Engaged'
            ELSE 'Highly Engaged'
        END as customer_maturity_stage
        
    FROM customer_journey_stages
),

funnel_analysis AS (
    SELECT 
        customer_fk,
        
        -- Funnel progression flags
        MAX(CASE WHEN journey_stage = 'Awareness' THEN 1 ELSE 0 END) as reached_awareness,
        MAX(CASE WHEN journey_stage = 'Interest' THEN 1 ELSE 0 END) as reached_interest,
        MAX(CASE WHEN journey_stage = 'Consideration' THEN 1 ELSE 0 END) as reached_consideration,
        MAX(CASE WHEN journey_stage = 'Intent' THEN 1 ELSE 0 END) as reached_intent,
        MAX(CASE WHEN journey_stage = 'Purchase' THEN 1 ELSE 0 END) as reached_purchase,
        
        -- Funnel timing
        MIN(CASE WHEN journey_stage = 'Awareness' THEN event_date END) as first_awareness_date,
        MIN(CASE WHEN journey_stage = 'Interest' THEN event_date END) as first_interest_date,
        MIN(CASE WHEN journey_stage = 'Consideration' THEN event_date END) as first_consideration_date,
        MIN(CASE WHEN journey_stage = 'Intent' THEN event_date END) as first_intent_date,
        MIN(CASE WHEN journey_stage = 'Purchase' THEN event_date END) as first_purchase_date,
        
        -- Conversion metrics
        COUNT(CASE WHEN journey_stage = 'Purchase' THEN 1 END) as total_purchases,
        COUNT(CASE WHEN journey_stage = 'Support' THEN 1 END) as total_support_events,
        
        -- Journey length
        DATE_DIFF('day', MIN(event_date), MAX(event_date)) as customer_journey_length_days,
        COUNT(*) as total_touchpoints
        
    FROM journey_metrics
    GROUP BY customer_fk
)

SELECT 
    jm.customer_fk,
    jm.event_date,
    jm.event_type,
    jm.touchpoint_type,
    jm.touchpoint_detail,
    jm.journey_stage,
    jm.customer_event_sequence,
    jm.customer_maturity_stage,
    
    -- Timing metrics
    jm.days_since_prev_event,
    jm.days_to_next_event,
    jm.daily_web_events_count,
    
    -- Event flags
    jm.is_conversion_event,
    jm.is_support_event,
    
    -- Next event prediction
    jm.next_event_type,
    jm.next_event_date,
    
    -- Customer funnel progression (from funnel_analysis)
    fa.reached_awareness,
    fa.reached_interest,
    fa.reached_consideration,
    fa.reached_intent,
    fa.reached_purchase,
    
    -- Funnel timing
    fa.first_awareness_date,
    fa.first_interest_date,
    fa.first_consideration_date,
    fa.first_intent_date,
    fa.first_purchase_date,
    
    -- Customer-level metrics
    fa.total_purchases,
    fa.total_support_events,
    fa.customer_journey_length_days,
    fa.total_touchpoints,
    
    -- Conversion time calculations
    CASE 
        WHEN fa.first_purchase_date IS NOT NULL AND fa.first_awareness_date IS NOT NULL THEN
            DATE_DIFF('day', fa.first_awareness_date, fa.first_purchase_date)
        ELSE NULL
    END as awareness_to_purchase_days,
    
    CASE 
        WHEN fa.first_purchase_date IS NOT NULL AND fa.first_intent_date IS NOT NULL THEN
            DATE_DIFF('day', fa.first_intent_date, fa.first_purchase_date)
        ELSE NULL
    END as intent_to_purchase_days,
    
    -- Journey efficiency score (higher = faster conversion)
    CASE 
        WHEN fa.reached_purchase = 1 AND fa.customer_journey_length_days > 0 THEN
            ROUND(1.0 / fa.customer_journey_length_days * 100, 2)
        ELSE 0
    END as journey_efficiency_score,
    
    -- Risk flags
    CASE 
        WHEN jm.journey_stage = 'Intent' AND jm.days_to_next_event > 7 THEN TRUE
        ELSE FALSE
    END as at_risk_of_abandonment,
    
    CASE 
        WHEN jm.touchpoint_type = 'support' AND jm.days_since_prev_event <= 1 THEN TRUE
        ELSE FALSE
    END as immediate_post_purchase_support,
    
    -- References
    jm.order_sk,
    jm.support_ticket_sk,
    
    -- Metadata
    CURRENT_TIMESTAMP as last_updated

FROM journey_metrics jm
LEFT JOIN funnel_analysis fa ON jm.customer_fk = fa.customer_fk
ORDER BY jm.customer_fk, jm.event_date