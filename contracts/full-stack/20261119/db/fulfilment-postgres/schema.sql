--
-- PostgreSQL database dump
--

\restrict 38ybpfUzlqpgBvOi0abOzg9ZxzQPiBZKYcnkuYNUtdtnjjhfIe5Le3Db1d2KwK4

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
-- Name: flyway_schema_history; Type: TABLE; Schema: public; Owner: fulfilment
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


ALTER TABLE public.flyway_schema_history OWNER TO fulfilment;

--
-- Name: fulfilment_reconciliation; Type: TABLE; Schema: public; Owner: fulfilment
--

CREATE TABLE public.fulfilment_reconciliation (
    order_id uuid NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    status text DEFAULT 'open'::text NOT NULL,
    operator_id text,
    note text,
    resolved_at timestamp with time zone,
    CONSTRAINT fulfilment_reconciliation_resolution_check CHECK ((((status = 'open'::text) AND (operator_id IS NULL) AND (resolved_at IS NULL)) OR ((status = 'resolved'::text) AND (operator_id IS NOT NULL) AND (resolved_at IS NOT NULL)))),
    CONSTRAINT fulfilment_reconciliation_status_check CHECK ((status = ANY (ARRAY['open'::text, 'resolved'::text])))
);


ALTER TABLE public.fulfilment_reconciliation OWNER TO fulfilment;

--
-- Name: fulfilment_task; Type: TABLE; Schema: public; Owner: fulfilment
--

CREATE TABLE public.fulfilment_task (
    order_id uuid NOT NULL,
    state text NOT NULL,
    items jsonb NOT NULL,
    shipping_address jsonb NOT NULL,
    tracking_no text,
    carrier text,
    failure_reason text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT fulfilment_task_state_check CHECK ((state = ANY (ARRAY['PENDING'::text, 'PICKING'::text, 'PACKED'::text, 'DISPATCHED'::text, 'DISPATCH_FAILED'::text, 'CANCELLED'::text])))
);


ALTER TABLE public.fulfilment_task OWNER TO fulfilment;

--
-- Name: outbox_events; Type: TABLE; Schema: public; Owner: fulfilment
--

CREATE TABLE public.outbox_events (
    id uuid NOT NULL,
    aggregate_id text NOT NULL,
    payload jsonb NOT NULL,
    trace_parent text,
    correlation_id text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.outbox_events OWNER TO fulfilment;

--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: public; Owner: fulfilment
--

ALTER TABLE ONLY public.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: fulfilment_reconciliation fulfilment_reconciliation_pkey; Type: CONSTRAINT; Schema: public; Owner: fulfilment
--

ALTER TABLE ONLY public.fulfilment_reconciliation
    ADD CONSTRAINT fulfilment_reconciliation_pkey PRIMARY KEY (order_id);


--
-- Name: fulfilment_task fulfilment_task_pkey; Type: CONSTRAINT; Schema: public; Owner: fulfilment
--

ALTER TABLE ONLY public.fulfilment_task
    ADD CONSTRAINT fulfilment_task_pkey PRIMARY KEY (order_id);


--
-- Name: outbox_events outbox_events_pkey; Type: CONSTRAINT; Schema: public; Owner: fulfilment
--

ALTER TABLE ONLY public.outbox_events
    ADD CONSTRAINT outbox_events_pkey PRIMARY KEY (id);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: public; Owner: fulfilment
--

CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);


--
-- Name: fulfilment_reconciliation_status_created_at_idx; Type: INDEX; Schema: public; Owner: fulfilment
--

CREATE INDEX fulfilment_reconciliation_status_created_at_idx ON public.fulfilment_reconciliation USING btree (status, created_at DESC);


--
-- Name: fulfilment_reconciliation fulfilment_reconciliation_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fulfilment
--

ALTER TABLE ONLY public.fulfilment_reconciliation
    ADD CONSTRAINT fulfilment_reconciliation_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.fulfilment_task(order_id) ON DELETE CASCADE;


--
-- Name: dbz_publication; Type: PUBLICATION; Schema: -; Owner: fulfilment
--

CREATE PUBLICATION dbz_publication WITH (publish = 'insert, update, delete, truncate');


ALTER PUBLICATION dbz_publication OWNER TO fulfilment;

--
-- Name: dbz_publication outbox_events; Type: PUBLICATION TABLE; Schema: public; Owner: fulfilment
--

ALTER PUBLICATION dbz_publication ADD TABLE ONLY public.outbox_events;


--
-- PostgreSQL database dump complete
--

\unrestrict 38ybpfUzlqpgBvOi0abOzg9ZxzQPiBZKYcnkuYNUtdtnjjhfIe5Le3Db1d2KwK4

