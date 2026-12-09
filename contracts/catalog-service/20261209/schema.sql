--
-- PostgreSQL database dump
--

\restrict OLiW1BajTdHjkmu0ULsFzg556l26J6ExCEsfiMclUiNlRvfdNSMlIIvXFQd2f6V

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
-- Name: catalog; Type: TABLE; Schema: public; Owner: catalog
--

CREATE TABLE public.catalog (
    id uuid NOT NULL,
    name text NOT NULL,
    description text NOT NULL,
    price_cents integer NOT NULL,
    sku text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    long_description text,
    image_url text,
    image_alt text,
    status text DEFAULT 'active'::text NOT NULL,
    CONSTRAINT catalog_image_url_alt_paired CHECK (((image_url IS NULL) = (image_alt IS NULL))),
    CONSTRAINT catalog_status_check CHECK ((status = ANY (ARRAY['active'::text, 'retired'::text])))
);


ALTER TABLE public.catalog OWNER TO catalog;

--
-- Name: flyway_schema_history; Type: TABLE; Schema: public; Owner: catalog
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


ALTER TABLE public.flyway_schema_history OWNER TO catalog;

--
-- Name: catalog catalog_pkey; Type: CONSTRAINT; Schema: public; Owner: catalog
--

ALTER TABLE ONLY public.catalog
    ADD CONSTRAINT catalog_pkey PRIMARY KEY (id);


--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: public; Owner: catalog
--

ALTER TABLE ONLY public.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: catalog_sku_key; Type: INDEX; Schema: public; Owner: catalog
--

CREATE UNIQUE INDEX catalog_sku_key ON public.catalog USING btree (sku);


--
-- Name: catalog_status_created_at_id_idx; Type: INDEX; Schema: public; Owner: catalog
--

CREATE INDEX catalog_status_created_at_id_idx ON public.catalog USING btree (status, created_at DESC, id DESC);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: public; Owner: catalog
--

CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);


--
-- PostgreSQL database dump complete
--

\unrestrict OLiW1BajTdHjkmu0ULsFzg556l26J6ExCEsfiMclUiNlRvfdNSMlIIvXFQd2f6V

