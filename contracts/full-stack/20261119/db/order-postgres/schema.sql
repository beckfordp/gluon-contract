--
-- PostgreSQL database dump
--

\restrict Vi8GfRyfa1jL8nX4ssvb2sNpmvkeuZoebEkx7uXaZvxiuUifvszAgu60GAVhnik

-- Dumped from database version 16.15
-- Dumped by pg_dump version 16.15

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: flyway_schema_history; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public.flyway_schema_history (
    installed_rank integer NOT NULL,
    version character varying(50),
    description character varying(200) NOT NULL,
    type character varying(20) NOT NULL,
    script character varying(1000) NOT NULL,
    checksum integer,
    installed_by character varying(100) NOT NULL,
    installed_on timestamp without time zone DEFAULT now() NOT NULL,
    execution_time integer NOT NULL,
    success boolean NOT NULL
);


ALTER TABLE public.flyway_schema_history OWNER TO "order";

--
-- Name: order; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public."order" (
    id uuid NOT NULL,
    customer_id text NOT NULL,
    total_cents integer NOT NULL,
    status text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    shipping_address jsonb,
    guest_email text,
    CONSTRAINT order_status_check CHECK ((status = ANY (ARRAY['confirmed'::text, 'payment_failed'::text, 'cancelled'::text, 'authorized'::text, 'dispatched'::text, 'dispatch_failed'::text])))
);


ALTER TABLE public."order" OWNER TO "order";

--
-- Name: order_cancellation_audit; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public.order_cancellation_audit (
    order_id uuid NOT NULL,
    actor_type text NOT NULL,
    actor_id text NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT order_cancellation_audit_actor_type_check CHECK ((actor_type = ANY (ARRAY['customer'::text, 'operator'::text, 'system'::text]))),
    CONSTRAINT order_cancellation_audit_reason_check CHECK ((reason = ANY (ARRAY['customer'::text, 'auth_expired'::text, 'stale'::text, 'operator'::text])))
);


ALTER TABLE public.order_cancellation_audit OWNER TO "order";

--
-- Name: order_items; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public.order_items (
    id uuid NOT NULL,
    order_id uuid NOT NULL,
    sku text NOT NULL,
    product_name text NOT NULL,
    unit_price_cents integer NOT NULL,
    quantity integer NOT NULL,
    CONSTRAINT order_items_quantity_check CHECK ((quantity > 0)),
    CONSTRAINT order_items_unit_price_cents_check CHECK ((unit_price_cents >= 0))
);


ALTER TABLE public.order_items OWNER TO "order";

--
-- Name: order_reconciliation; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public.order_reconciliation (
    order_id uuid NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    status text DEFAULT 'open'::text NOT NULL,
    operator_id text,
    note text,
    resolved_at timestamp with time zone,
    CONSTRAINT order_reconciliation_resolution_check CHECK ((((status = 'open'::text) AND (operator_id IS NULL) AND (resolved_at IS NULL)) OR ((status = 'resolved'::text) AND (operator_id IS NOT NULL) AND (resolved_at IS NOT NULL)))),
    CONSTRAINT order_reconciliation_status_check CHECK ((status = ANY (ARRAY['open'::text, 'resolved'::text])))
);


ALTER TABLE public.order_reconciliation OWNER TO "order";

--
-- Name: outbox_events; Type: TABLE; Schema: public; Owner: order
--

CREATE TABLE public.outbox_events (
    id uuid NOT NULL,
    aggregate_id text NOT NULL,
    payload jsonb NOT NULL,
    trace_parent text,
    correlation_id text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.outbox_events OWNER TO "order";

--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: order_cancellation_audit order_cancellation_audit_pkey; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_cancellation_audit
    ADD CONSTRAINT order_cancellation_audit_pkey PRIMARY KEY (order_id);


--
-- Name: order_items order_items_pkey; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_pkey PRIMARY KEY (id);


--
-- Name: order order_pkey; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public."order"
    ADD CONSTRAINT order_pkey PRIMARY KEY (id);


--
-- Name: order_reconciliation order_reconciliation_pkey; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_reconciliation
    ADD CONSTRAINT order_reconciliation_pkey PRIMARY KEY (order_id);


--
-- Name: outbox_events outbox_events_pkey; Type: CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.outbox_events
    ADD CONSTRAINT outbox_events_pkey PRIMARY KEY (id);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: public; Owner: order
--

CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);


--
-- Name: order_reconciliation_status_created_at_idx; Type: INDEX; Schema: public; Owner: order
--

CREATE INDEX order_reconciliation_status_created_at_idx ON public.order_reconciliation USING btree (status, created_at DESC);


--
-- Name: order_cancellation_audit order_cancellation_audit_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_cancellation_audit
    ADD CONSTRAINT order_cancellation_audit_order_id_fkey FOREIGN KEY (order_id) REFERENCES public."order"(id) ON DELETE CASCADE;


--
-- Name: order_items order_items_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES public."order"(id) ON DELETE CASCADE;


--
-- Name: order_reconciliation order_reconciliation_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: order
--

ALTER TABLE ONLY public.order_reconciliation
    ADD CONSTRAINT order_reconciliation_order_id_fkey FOREIGN KEY (order_id) REFERENCES public."order"(id) ON DELETE CASCADE;


--
-- Name: dbz_publication; Type: PUBLICATION; Schema: -; Owner: order
--

CREATE PUBLICATION dbz_publication WITH (publish = 'insert, update, delete, truncate');


ALTER PUBLICATION dbz_publication OWNER TO "order";

--
-- Name: dbz_publication outbox_events; Type: PUBLICATION TABLE; Schema: public; Owner: order
--

ALTER PUBLICATION dbz_publication ADD TABLE ONLY public.outbox_events;


--
-- PostgreSQL database dump complete
--

\unrestrict Vi8GfRyfa1jL8nX4ssvb2sNpmvkeuZoebEkx7uXaZvxiuUifvszAgu60GAVhnik

