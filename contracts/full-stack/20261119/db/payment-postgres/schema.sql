--
-- PostgreSQL database dump
--

\restrict 1m7yzj0t7BAL9sTXg7CqimTSq39zVe4bzMfpt4TDA9WXW8NMAnuViindbRdX3R3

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
-- Name: flyway_schema_history; Type: TABLE; Schema: public; Owner: payment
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


ALTER TABLE public.flyway_schema_history OWNER TO payment;

--
-- Name: outbox_events; Type: TABLE; Schema: public; Owner: payment
--

CREATE TABLE public.outbox_events (
    id uuid NOT NULL,
    aggregate_id text NOT NULL,
    payload jsonb NOT NULL,
    trace_parent text,
    correlation_id text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.outbox_events OWNER TO payment;

--
-- Name: payment; Type: TABLE; Schema: public; Owner: payment
--

CREATE TABLE public.payment (
    id uuid NOT NULL,
    order_id text NOT NULL,
    amount_cents integer NOT NULL,
    status text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    payment_method_id uuid,
    auth_id text,
    expires_at timestamp with time zone,
    decline_reason text,
    CONSTRAINT payment_status_check CHECK ((status = ANY (ARRAY['pending'::text, 'authorized'::text, 'captured'::text, 'failed'::text, 'voided'::text])))
);


ALTER TABLE public.payment OWNER TO payment;

--
-- Name: payment_methods; Type: TABLE; Schema: public; Owner: payment
--

CREATE TABLE public.payment_methods (
    id uuid NOT NULL,
    customer_id text NOT NULL,
    card_token text NOT NULL,
    last4 text NOT NULL,
    brand text NOT NULL,
    expiry text NOT NULL,
    billing_address jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT payment_methods_brand_check CHECK ((brand = ANY (ARRAY['visa'::text, 'mastercard'::text, 'amex'::text, 'other'::text])))
);


ALTER TABLE public.payment_methods OWNER TO payment;

--
-- Name: payment_reconciliation; Type: TABLE; Schema: public; Owner: payment
--

CREATE TABLE public.payment_reconciliation (
    order_id text NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    status text DEFAULT 'open'::text NOT NULL,
    operator_id text,
    note text,
    resolved_at timestamp with time zone,
    CONSTRAINT payment_reconciliation_resolution_check CHECK ((((status = 'open'::text) AND (operator_id IS NULL) AND (resolved_at IS NULL)) OR ((status = 'resolved'::text) AND (operator_id IS NOT NULL) AND (resolved_at IS NOT NULL)))),
    CONSTRAINT payment_reconciliation_status_check CHECK ((status = ANY (ARRAY['open'::text, 'resolved'::text])))
);


ALTER TABLE public.payment_reconciliation OWNER TO payment;

--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: outbox_events outbox_events_pkey; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.outbox_events
    ADD CONSTRAINT outbox_events_pkey PRIMARY KEY (id);


--
-- Name: payment_methods payment_methods_pkey; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment_methods
    ADD CONSTRAINT payment_methods_pkey PRIMARY KEY (id);


--
-- Name: payment payment_order_id_key; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment
    ADD CONSTRAINT payment_order_id_key UNIQUE (order_id);


--
-- Name: payment payment_pkey; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment
    ADD CONSTRAINT payment_pkey PRIMARY KEY (id);


--
-- Name: payment_reconciliation payment_reconciliation_pkey; Type: CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment_reconciliation
    ADD CONSTRAINT payment_reconciliation_pkey PRIMARY KEY (order_id);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: public; Owner: payment
--

CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);


--
-- Name: payment_authorized_expires_at_idx; Type: INDEX; Schema: public; Owner: payment
--

CREATE INDEX payment_authorized_expires_at_idx ON public.payment USING btree (expires_at) WHERE (status = 'authorized'::text);


--
-- Name: payment_reconciliation_status_created_at_idx; Type: INDEX; Schema: public; Owner: payment
--

CREATE INDEX payment_reconciliation_status_created_at_idx ON public.payment_reconciliation USING btree (status, created_at DESC);


--
-- Name: payment payment_payment_method_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment
    ADD CONSTRAINT payment_payment_method_id_fkey FOREIGN KEY (payment_method_id) REFERENCES public.payment_methods(id);


--
-- Name: payment_reconciliation payment_reconciliation_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: payment
--

ALTER TABLE ONLY public.payment_reconciliation
    ADD CONSTRAINT payment_reconciliation_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.payment(order_id) ON DELETE CASCADE;


--
-- Name: dbz_publication; Type: PUBLICATION; Schema: -; Owner: payment
--

CREATE PUBLICATION dbz_publication WITH (publish = 'insert, update, delete, truncate');


ALTER PUBLICATION dbz_publication OWNER TO payment;

--
-- Name: dbz_publication outbox_events; Type: PUBLICATION TABLE; Schema: public; Owner: payment
--

ALTER PUBLICATION dbz_publication ADD TABLE ONLY public.outbox_events;


--
-- PostgreSQL database dump complete
--

\unrestrict 1m7yzj0t7BAL9sTXg7CqimTSq39zVe4bzMfpt4TDA9WXW8NMAnuViindbRdX3R3

