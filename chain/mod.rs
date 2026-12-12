// Copyright (c) 2026 Aldianokto
// Distributed under the Apache License, see the accompanying
// file LICENSE or https://www.apache.org/licenses/LICENSE-2.0.

//! The chain itself: blocks, transactions, the chain state, validation and
//! the proof of work check. (The consensus parameters are in `consensus`.)

pub mod block;
pub mod blockchain;
pub mod pow;
pub mod transaction;
pub mod validation;
