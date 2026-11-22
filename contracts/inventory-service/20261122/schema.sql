--
-- PostgreSQL database dump
--

\restrict sF6sIPgavfoArggPbHynUaVsJ7zZh53jOteoBd3Tc8vGWk0RNbZjwS8bEwk73CS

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
-- Name: flyway_schema_history; Type: TABLE; Schema: public; Owner: inventory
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


ALTER TABLE public.flyway_schema_history OWNER TO inventory;

--
-- Name: inventory; Type: TABLE; Schema: public; Owner: inventory
--

CREATE TABLE public.inventory (
    id uuid NOT NULL,
    sku text NOT NULL,
    quantity_available integer NOT NULL,
    quantity_reserved integer NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT inventory_quantity_available_nonnegative CHECK ((quantity_available >= 0)),
    CONSTRAINT inventory_quantity_reserved_nonnegative CHECK ((quantity_reserved >= 0))
);


ALTER TABLE public.inventory OWNER TO inventory;

--
-- Name: inventory_reconciliation; Type: TABLE; Schema: public; Owner: inventory
--

CREATE TABLE public.inventory_reconciliation (
    order_id uuid NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    status text DEFAULT 'open'::text NOT NULL,
    operator_id text,
    note text,
    resolved_at timestamp with time zone,
    CONSTRAINT inventory_reconciliation_resolution_check CHECK ((((status = 'open'::text) AND (operator_id IS NULL) AND (resolved_at IS NULL)) OR ((status = 'resolved'::text) AND (operator_id IS NOT NULL) AND (resolved_at IS NOT NULL)))),
    CONSTRAINT inventory_reconciliation_status_check CHECK ((status = ANY (ARRAY['open'::text, 'resolved'::text])))
);


ALTER TABLE public.inventory_reconciliation OWNER TO inventory;

--
-- Name: order_reservations; Type: TABLE; Schema: public; Owner: inventory
--

CREATE TABLE public.order_reservations (
    order_id uuid NOT NULL,
    order_item_id uuid NOT NULL,
    line_no integer NOT NULL,
    sku text NOT NULL,
    quantity integer NOT NULL,
    status text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    released_at timestamp with time zone,
    CONSTRAINT order_reservations_quantity_check CHECK ((quantity > 0)),
    CONSTRAINT order_reservations_status_check CHECK ((status = ANY (ARRAY['active'::text, 'released'::text, 'shipped'::text])))
);


ALTER TABLE public.order_reservations OWNER TO inventory;

--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: public; Owner: inventory
--

ALTER TABLE ONLY public.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: inventory inventory_pkey; Type: CONSTRAINT; Schema: public; Owner: inventory
--

ALTER TABLE ONLY public.inventory
    ADD CONSTRAINT inventory_pkey PRIMARY KEY (id);


--
-- Name: inventory_reconciliation inventory_reconciliation_pkey; Type: CONSTRAINT; Schema: public; Owner: inventory
--

ALTER TABLE ONLY public.inventory_reconciliation
    ADD CONSTRAINT inventory_reconciliation_pkey PRIMARY KEY (order_id);


--
-- Name: inventory inventory_sku_unique; Type: CONSTRAINT; Schema: public; Owner: inventory
--

ALTER TABLE ONLY public.inventory
    ADD CONSTRAINT inventory_sku_unique UNIQUE (sku);


--
-- Name: order_reservations order_reservations_pkey; Type: CONSTRAINT; Schema: public; Owner: inventory
--

ALTER TABLE ONLY public.order_reservations
    ADD CONSTRAINT order_reservations_pkey PRIMARY KEY (order_id, order_item_id);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: public; Owner: inventory
--

CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);


--
-- Name: inventory_reconciliation_status_created_at_idx; Type: INDEX; Schema: public; Owner: inventory
--

CREATE INDEX inventory_reconciliation_status_created_at_idx ON public.inventory_reconciliation USING btree (status, created_at DESC);


--
-- PostgreSQL database dump complete
--

\unrestrict sF6sIPgavfoArggPbHynUaVsJ7zZh53jOteoBd3Tc8vGWk0RNbZjwS8bEwk73CS

